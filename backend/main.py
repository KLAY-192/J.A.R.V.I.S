import asyncio
import logging
from fastapi import FastAPI, WebSocket, Response, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi import Query
import httpx
import hmac
import os
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from backend.ai_brain import AIBrain
from backend.voice_engine import FishAudioClient
from backend.vision_engine import GestureController
from backend.system_control import get_system_stats, execute_system_tool
from backend.security_manager import save_secret, lock_windows_workstation, get_secret, keyring, win32cred
from urllib.parse import urlparse
from backend.gmail_service import begin_gmail_authorization, complete_gmail_authorization, list_recent_messages

app = FastAPI(title="J.A.R.V.I.S Blue Edition Core")
DEVICE_TOKEN = os.environ.get("JARVIS_DEVICE_TOKEN", "")
if len(DEVICE_TOKEN) < 32:
    raise RuntimeError("JARVIS_DEVICE_TOKEN must be set to a random secret of at least 32 characters.")

@app.middleware("http")
async def require_device_token(request: Request, call_next):
    if request.url.path in {"/health", "/api/local-pair", "/api/gmail/callback"}:
        return await call_next(request)
    supplied = request.headers.get("authorization", "")
    expected = f"Bearer {DEVICE_TOKEN}"
    if not hmac.compare_digest(supplied, expected):
        return JSONResponse(status_code=401, content={"detail": "Device pairing required."})
    return await call_next(request)

logger = logging.getLogger("jarvis")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "null"], allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?", allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Authorization"])

brain = AIBrain()
fish_audio = FishAudioClient()
vision = GestureController()
chat_history = []

class ChatRequest(BaseModel):
    message: str

class SettingsRequest(BaseModel):
    groq_api_key: str | None = None
    gemini_api_key: str | None = None
    primary_provider: str = "groq"
    fish_audio_url: str = "http://127.0.0.1:8080"
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: str | None = None

class ConfirmRequest(BaseModel):
    action: str
    params: dict

@app.get("/health")
async def health():
    return {"status": "ok", "service": "jarvis-blue-edition"}

@app.get("/api/local-pair")
async def local_pair(request: Request):
    # Only the local Windows UI may retrieve the pairing token. Phones must
    # receive it through the user's explicit pairing step.
    host = request.client.host if request.client else ""
    if host not in {"127.0.0.1", "::1"}:
        raise HTTPException(status_code=403, detail="Local pairing is available only on this computer.")
    return {"device_token": DEVICE_TOKEN}

@app.get("/api/status")
async def status():
    return {
        "system": get_system_stats(),
        "fish_audio_online": await fish_audio.check_health(),
        "camera_active": vision.enabled,
        "primary_provider": brain.primary_provider,
    }

@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    result = await brain.process_message(req.message, chat_history[-10:])
    chat_history.append({"role": "user", "content": req.message})
    chat_history.append({"role": "assistant", "content": result["reply"]})
    return result

@app.post("/api/tts")
async def speak(req: ChatRequest):
    try:
        audio_bytes = await fish_audio.synthesize_speech(req.message)
    except Exception as exc:
        logger.warning("Fish Audio synthesis failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Fish Audio is unavailable or rejected the request.") from exc
    return Response(content=audio_bytes, media_type="audio/wav")

@app.post("/api/camera/toggle")
async def toggle_camera(enabled: bool):
    try:
        vision.toggle(enabled)
        return {"camera_active": vision.enabled}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.post("/api/settings")
async def update_settings(req: SettingsRequest):
    if req.primary_provider not in {"groq", "gemini"}:
        raise HTTPException(status_code=400, detail="Unsupported provider.")
    if (req.groq_api_key or req.gemini_api_key or req.google_oauth_client_id or req.google_oauth_client_secret) and keyring is None and win32cred is None:
        raise HTTPException(status_code=503, detail="Windows credential storage is unavailable; install keyring before saving API keys.")
    fish_url = urlparse(req.fish_audio_url)
    if fish_url.scheme != "http" or fish_url.hostname not in {"127.0.0.1", "localhost"}:
        raise HTTPException(status_code=400, detail="Fish Audio must use a local HTTP address.")
    try:
        if req.groq_api_key:
            save_secret("GROQ_API_KEY", req.groq_api_key)
        if req.gemini_api_key:
            save_secret("GEMINI_API_KEY", req.gemini_api_key)
        if req.google_oauth_client_id:
            save_secret("GOOGLE_OAUTH_CLIENT_ID", req.google_oauth_client_id)
        if req.google_oauth_client_secret:
            save_secret("GOOGLE_OAUTH_CLIENT_SECRET", req.google_oauth_client_secret)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not save API key to Windows Credential Manager ({type(exc).__name__}).") from exc
    brain.primary_provider = req.primary_provider
    fish_audio.base_url = req.fish_audio_url
    return {"status": "SAVED"}

@app.get("/api/settings")
async def read_settings():
    return {
        "primary_provider": brain.primary_provider,
        "groq_configured": bool(get_secret("GROQ_API_KEY")),
        "gemini_configured": bool(get_secret("GEMINI_API_KEY")),
        "fish_audio_url": fish_audio.base_url,
        "gmail_connected": bool(get_secret("GMAIL_REFRESH_TOKEN")),
    }

@app.post("/api/confirm")
async def confirm_action(req: ConfirmRequest):
    if req.action not in {"delete_file", "send_email", "send_whatsapp", "run_powershell"}:
        raise HTTPException(status_code=400, detail="Only explicitly confirmable high-risk actions are accepted here.")
    return execute_system_tool(req.action, req.params, confirmed=True)

@app.get("/api/gmail/connect")
async def gmail_connect(request: Request):
    host = request.client.host if request.client else ""
    if host not in {"127.0.0.1", "::1"}:
        raise HTTPException(status_code=403, detail="Start Gmail authorization from the Windows app.")
    try:
        message = begin_gmail_authorization()
        return {"status": "AUTHORIZATION_STARTED", "message": message}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/api/gmail/callback")
async def gmail_callback(request: Request, code: str | None = None, state: str | None = None, error: str | None = None):
    host = request.client.host if request.client else ""
    if host not in {"127.0.0.1", "::1"}:
        raise HTTPException(status_code=403, detail="OAuth callback must return to the local Windows computer.")
    if error:
        raise HTTPException(status_code=400, detail="Google authorization was cancelled or denied.")
    if not code or not state:
        raise HTTPException(status_code=400, detail="OAuth callback is missing required parameters.")
    try:
        await complete_gmail_authorization(code, state)
        return {"status": "CONNECTED", "message": "تم ربط Gmail بصلاحية القراءة فقط."}
    except (ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=400, detail="تعذر إكمال ربط Gmail. تحقق من إعدادات OAuth ثم حاول مجدداً.") from exc

@app.get("/api/gmail/messages")
async def gmail_messages(max_results: int = Query(default=8, ge=1, le=20)):
    try:
        messages = await list_recent_messages(max_results)
        return {"messages": messages, "count": len(messages), "scope": "gmail.readonly"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="تعذر الوصول إلى Gmail حالياً.") from exc

@app.post("/api/security/lock")
async def lock_pc():
    result = execute_system_tool("lock_windows", {})
    return {"locked": result.get("status") == "SUCCESS", "message": result.get("message", "")}

@app.websocket("/ws/telemetry")
async def telemetry_ws(ws: WebSocket):
    protocols = ws.scope.get("subprotocols", [])
    supplied = protocols[1] if len(protocols) > 1 and protocols[0] == "jarvis-auth" else ""
    if not hmac.compare_digest(supplied, DEVICE_TOKEN):
        await ws.close(code=4401, reason="Device pairing required.")
        return
    await ws.accept(subprotocol="jarvis-auth")
    try:
        while True:
            gesture_data = vision.process_frame()
            stats = get_system_stats()
            await ws.send_json({"stats": stats, "vision": gesture_data})
            await asyncio.sleep(0.15)
    except Exception:
        vision.toggle(False)
