import asyncio
import logging
from fastapi import FastAPI, WebSocket, Response, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from backend.ai_brain import AIBrain
from backend.voice_engine import FishAudioClient
from backend.vision_engine import GestureController
from backend.system_control import get_system_stats, execute_system_tool
from backend.security_manager import save_secret, lock_windows_workstation, get_secret, keyring, win32cred, pair_device, authenticate_device
from urllib.parse import urlparse

app = FastAPI(title="J.A.R.V.I.S Blue Edition Core")
logger = logging.getLogger("jarvis")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "capacitor://localhost", "http://localhost"],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-JARVIS-Device-ID", "X-JARVIS-Device-Token"],
)
brain, fish_audio, vision = AIBrain(), FishAudioClient(), GestureController()
chat_history = []


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class PairRequest(BaseModel):
    pairing_code: str = Field(min_length=8, max_length=64)
    device_name: str = Field(min_length=1, max_length=48)


class SettingsRequest(BaseModel):
    groq_api_key: str | None = None
    gemini_api_key: str | None = None
    primary_provider: str = "groq"
    fish_audio_url: str = "http://127.0.0.1:8080"


class ConfirmRequest(BaseModel):
    action: str
    params: dict


async def require_device(
    device_id: str | None = Header(default=None, alias="X-JARVIS-Device-ID"),
    device_token: str | None = Header(default=None, alias="X-JARVIS-Device-Token"),
):
    if not authenticate_device(device_id, device_token):
        raise HTTPException(status_code=401, detail="Device pairing required or token revoked.")
    return device_id


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "jarvis"}


@app.post("/api/pair")
async def pair(req: PairRequest):
    result = pair_device(req.pairing_code, req.device_name)
    if result is None:
        raise HTTPException(status_code=401, detail="Invalid or already-used pairing code.")
    return result


@app.get("/api/status")
async def status(_: str = Depends(require_device)):
    return {"system": get_system_stats(), "fish_audio_online": await fish_audio.check_health(),
            "camera_active": vision.enabled, "primary_provider": brain.primary_provider}


@app.post("/api/chat")
async def chat(req: ChatRequest, _: str = Depends(require_device)):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    result = await brain.process_message(req.message, chat_history[-10:])
    chat_history.extend([{"role": "user", "content": req.message}, {"role": "assistant", "content": result["reply"]}])
    return result


@app.post("/api/tts")
async def speak(req: ChatRequest, _: str = Depends(require_device)):
    try:
        audio_bytes = await fish_audio.synthesize_speech(req.message)
    except Exception as exc:
        logger.warning("Fish Audio synthesis failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Fish Audio is unavailable or rejected the request.") from exc
    return Response(content=audio_bytes, media_type="audio/wav")


@app.post("/api/camera/toggle")
async def toggle_camera(enabled: bool, _: str = Depends(require_device)):
    try:
        vision.toggle(enabled)
        return {"camera_active": vision.enabled}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/settings")
async def update_settings(req: SettingsRequest, _: str = Depends(require_device)):
    if req.primary_provider not in {"groq", "gemini"}:
        raise HTTPException(status_code=400, detail="Unsupported provider.")
    if (req.groq_api_key or req.gemini_api_key) and keyring is None and win32cred is None:
        raise HTTPException(status_code=503, detail="Windows credential storage is unavailable; install keyring before saving API keys.")
    fish_url = urlparse(req.fish_audio_url)
    if fish_url.scheme != "http" or fish_url.hostname not in {"127.0.0.1", "localhost"}:
        raise HTTPException(status_code=400, detail="Fish Audio must use a local HTTP address.")
    try:
        if req.groq_api_key:
            save_secret("GROQ_API_KEY", req.groq_api_key)
        if req.gemini_api_key:
            save_secret("GEMINI_API_KEY", req.gemini_api_key)
    except Exception as exc:
        logger.error("Credential storage failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Could not save API key to Windows Credential Manager.") from exc
    brain.primary_provider, fish_audio.base_url = req.primary_provider, req.fish_audio_url
    return {"status": "SAVED"}


@app.get("/api/settings")
async def read_settings(_: str = Depends(require_device)):
    return {"primary_provider": brain.primary_provider, "groq_configured": bool(get_secret("GROQ_API_KEY")),
            "gemini_configured": bool(get_secret("GEMINI_API_KEY")), "fish_audio_url": fish_audio.base_url}


@app.post("/api/confirm")
async def confirm_action(req: ConfirmRequest, _: str = Depends(require_device)):
    if req.action not in {"delete_file", "send_email", "send_whatsapp", "run_powershell"}:
        raise HTTPException(status_code=400, detail="Only explicitly confirmable high-risk actions are accepted here.")
    return execute_system_tool(req.action, req.params, confirmed=True)


@app.post("/api/security/lock")
async def lock_pc(_: str = Depends(require_device)):
    return {"locked": lock_windows_workstation()}


@app.websocket("/ws/telemetry")
async def telemetry_ws(ws: WebSocket):
    await ws.accept()
    try:
        handshake = await asyncio.wait_for(ws.receive_json(), timeout=10)
        if not isinstance(handshake, dict) or not authenticate_device(handshake.get("device_id"), handshake.get("device_token")):
            await ws.close(code=4401, reason="Device pairing required.")
            return
        await ws.send_json({"type": "authenticated"})
        while True:
            gesture_data = vision.process_frame()
            await ws.send_json({"stats": get_system_stats(), "vision": gesture_data})
            await asyncio.sleep(0.15)
    except Exception:
        try:
            await ws.close()
        except Exception:
            pass
