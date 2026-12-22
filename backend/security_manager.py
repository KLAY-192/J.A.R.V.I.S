import ctypes
import hashlib
import hmac
import json
import os
import secrets
import threading
from pathlib import Path

try:
    import keyring
except ImportError:
    keyring = None
try:
    import win32cred
except ImportError:
    win32cred = None

SERVICE_NAME = "JARVIS_BLUE_EDITION"
_PAIR_LOCK = threading.Lock()


def save_secret(key_name: str, secret_value: str) -> None:
    if not secret_value:
        return
    if keyring is not None:
        keyring.set_password(SERVICE_NAME, key_name, secret_value)
        return
    if win32cred is not None:
        win32cred.CredWrite({
            "Type": win32cred.CRED_TYPE_GENERIC,
            "TargetName": f"{SERVICE_NAME}:{key_name}",
            "UserName": key_name,
            "CredentialBlob": secret_value,
            "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
        }, 0)
        return
    raise RuntimeError("No Windows credential store integration is available.")


def get_secret(key_name: str) -> str | None:
    if keyring is not None:
        return keyring.get_password(SERVICE_NAME, key_name)
    if win32cred is not None:
        try:
            blob = win32cred.CredRead(f"{SERVICE_NAME}:{key_name}", win32cred.CRED_TYPE_GENERIC, 0)["CredentialBlob"]
            if isinstance(blob, bytes):
                return blob.decode("utf-16-le") if b"\\x00" in blob else blob.decode("utf-8")
            return blob
        except Exception:
            return None
    return None


def delete_secret(key_name: str) -> None:
    if keyring is not None:
        try:
            keyring.delete_password(SERVICE_NAME, key_name)
        except Exception:
            pass
        return
    if win32cred is not None:
        try:
            win32cred.CredDelete(f"{SERVICE_NAME}:{key_name}", win32cred.CRED_TYPE_GENERIC, 0)
        except Exception:
            pass
        return
    raise RuntimeError("No Windows credential store integration is available.")


def _registry_path() -> Path:
    folder = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "JARVIS Blue Edition" / "security"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "paired_devices.json"


def _registry_key() -> bytes:
    key = get_secret("DEVICE_REGISTRY_HMAC_KEY")
    if not key:
        key = secrets.token_urlsafe(48)
        save_secret("DEVICE_REGISTRY_HMAC_KEY", key)
    return key.encode("utf-8")


def _token_digest(token: str) -> str:
    return hmac.new(_registry_key(), token.encode("utf-8"), hashlib.sha256).hexdigest()


def _read_devices() -> dict:
    try:
        data = json.loads(_registry_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("Device registry is unreadable; refusing authentication.")


def _write_devices(devices: dict) -> None:
    path = _registry_path()
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(devices, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, path)


def create_pairing_code() -> str:
    code = secrets.token_urlsafe(9)
    save_secret("PENDING_DEVICE_PAIRING_CODE", code)
    save_secret("PENDING_DEVICE_PAIRING_EXPIRES", str(__import__("time").time() + 300))
    return code


def pair_device(code: str, device_name: str) -> dict | None:
    if not isinstance(code, str) or not isinstance(device_name, str):
        return None
    name = " ".join(device_name.split())[:48]
    if not name or len(code) > 64:
        return None
    with _PAIR_LOCK:
        expected = get_secret("PENDING_DEVICE_PAIRING_CODE")
        expires = get_secret("PENDING_DEVICE_PAIRING_EXPIRES")
        try:
            valid_window = expires is not None and __import__("time").time() <= float(expires)
        except (TypeError, ValueError):
            valid_window = False
        if not expected or not valid_window or not hmac.compare_digest(code, expected):
            return None
        delete_secret("PENDING_DEVICE_PAIRING_CODE")
        delete_secret("PENDING_DEVICE_PAIRING_EXPIRES")
        device_id, token = secrets.token_urlsafe(12), secrets.token_urlsafe(32)
        devices = _read_devices()
        devices[device_id] = {
            "name": name,
            "token_hash": _token_digest(token),
            "created_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        }
        _write_devices(devices)
        return {"device_id": device_id, "device_token": token}


def authenticate_device(device_id: str | None, token: str | None) -> bool:
    if not device_id or not token or len(device_id) > 64 or len(token) > 256:
        return False
    try:
        record = _read_devices().get(device_id)
        expected = record.get("token_hash", "") if isinstance(record, dict) else ""
        return bool(expected) and hmac.compare_digest(expected, _token_digest(token))
    except (OSError, RuntimeError):
        return False


def revoke_device(device_id: str) -> bool:
    with _PAIR_LOCK:
        devices = _read_devices()
        if device_id not in devices:
            return False
        del devices[device_id]
        _write_devices(devices)
        return True


def lock_windows_workstation() -> bool:
    try:
        ctypes.windll.user32.LockWorkStation()
        return True
    except Exception:
        return False
