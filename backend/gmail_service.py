import asyncio
import hmac
import secrets
import webbrowser
from urllib.parse import urlencode

import httpx

from backend.security_manager import get_secret, save_secret

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"
REDIRECT_URI = "http://127.0.0.1:8000/api/gmail/callback"
GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"

_pending_state: str | None = None


def begin_gmail_authorization() -> str:
    global _pending_state
    client_id = get_secret("GOOGLE_OAUTH_CLIENT_ID")
    if not client_id:
        raise ValueError("أدخل Google OAuth Client ID في إعدادات JARVIS أولاً.")
    _pending_state = secrets.token_urlsafe(32)
    url = AUTH_ENDPOINT + "?" + urlencode({
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": GMAIL_SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": _pending_state,
    })
    webbrowser.open(url)
    return "تم فتح صفحة Google للموافقة على قراءة البريد فقط."


async def complete_gmail_authorization(code: str, state: str) -> None:
    global _pending_state
    client_id = get_secret("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = get_secret("GOOGLE_OAUTH_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ValueError("بيانات Google OAuth غير مكتملة.")
    if not _pending_state or not hmac.compare_digest(state, _pending_state):
        raise ValueError("طلب OAuth غير صالح أو انتهت صلاحيته.")
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(TOKEN_ENDPOINT, data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "grant_type": "authorization_code",
        })
        response.raise_for_status()
        token_data = response.json()
    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        raise ValueError("Google لم يُرجع Refresh Token. أعد الموافقة مع خيار الوصول دون اتصال.")
    save_secret("GMAIL_REFRESH_TOKEN", refresh_token)
    _pending_state = None


async def _access_token() -> str:
    client_id = get_secret("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = get_secret("GOOGLE_OAUTH_CLIENT_SECRET")
    refresh_token = get_secret("GMAIL_REFRESH_TOKEN")
    if not all((client_id, client_secret, refresh_token)):
        raise ValueError("اربط Gmail من إعدادات JARVIS أولاً.")
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(TOKEN_ENDPOINT, data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        })
        response.raise_for_status()
        return response.json()["access_token"]


async def list_recent_messages(max_results: int = 8) -> list[dict]:
    access_token = await _access_token()
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{GMAIL_API}/messages",
            headers=headers,
            params={"maxResults": max_results, "q": "newer_than:30d"},
        )
        response.raise_for_status()
        ids = [item["id"] for item in response.json().get("messages", [])]
        async def get_one(message_id: str) -> dict:
            detail = await client.get(
                f"{GMAIL_API}/messages/{message_id}",
                headers=headers,
                params={"format": "metadata", "metadataHeaders": ["From", "Subject", "Date"]},
            )
            detail.raise_for_status()
            data = detail.json()
            headers_map = {
                item.get("name", "").lower(): item.get("value", "")
                for item in data.get("payload", {}).get("headers", [])
            }
            return {
                "id": data.get("id"),
                "from": headers_map.get("from", ""),
                "subject": headers_map.get("subject", "(بدون عنوان)"),
                "date": headers_map.get("date", ""),
                "snippet": data.get("snippet", ""),
            }
        return await asyncio.gather(*(get_one(message_id) for message_id in ids))
