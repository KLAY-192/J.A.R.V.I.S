"""Generate a one-time pairing code on the Windows PC: python -m backend.pairing_code"""
from backend.security_manager import create_pairing_code

if __name__ == "__main__":
    try:
        code = create_pairing_code()
    except Exception as exc:
        raise SystemExit(f"Cannot create pairing code: {type(exc).__name__}") from exc
    print("\nJARVIS one-time device pairing code:")
    print(code)
    print("\nEnter this code in your trusted JARVIS mobile app. It is single-use.\n")
