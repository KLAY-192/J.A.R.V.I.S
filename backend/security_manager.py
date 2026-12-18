import ctypes
try:
    import keyring
except ImportError:
    keyring = None
try:
    import win32cred
except ImportError:
    win32cred = None

SERVICE_NAME = "JARVIS_BLUE_EDITION"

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
                return blob.decode("utf-16-le") if b"\x00" in blob else blob.decode("utf-8")
            return blob
        except Exception:
            return None
    return None

def lock_windows_workstation() -> bool:
    try:
        ctypes.windll.user32.LockWorkStation()
        return True
    except Exception:
        return False
