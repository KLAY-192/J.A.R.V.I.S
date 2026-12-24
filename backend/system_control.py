import os
import subprocess
import webbrowser
import psutil
import json
import urllib.request
import urllib.error
import ctypes
from enum import Enum
from urllib.parse import urlparse

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

SAFE_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "explorer": "explorer.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
}

def get_system_stats() -> dict:
    battery = psutil.sensors_battery()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_percent": psutil.virtual_memory().percent,
        "ram_used_gb": round(psutil.virtual_memory().used / (1024**3), 1),
        "battery_percent": battery.percent if battery else 100,
        "power_plugged": battery.power_plugged if battery else True,
    }

def execute_rust_command(command: str) -> dict | None:
    token = os.environ.get("JARVIS_DEVICE_TOKEN", "")
    if len(token) < 32:
        return None
    payload = json.dumps({"command": command}).encode("utf-8")
    request = urllib.request.Request(
        "http://127.0.0.1:8765/api/command",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=2.5) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def execute_system_tool(action: str, params: dict, confirmed: bool = False) -> dict:
    # تصنيف المخاطر
    high_risk_actions = {"delete_file", "send_email", "send_whatsapp", "run_powershell"}
    if action in high_risk_actions and not confirmed:
        return {
            "status": "CONFIRMATION_REQUIRED",
            "risk": RiskLevel.HIGH,
            "action": action,
            "params": params,
            "message": f"يتطلب الإجراء ({action}) تأكيداً صريحاً منك قبل التنفيذ."
        }

    if action == "get_system_stats":
        return {"status": "SUCCESS", "data": get_system_stats()}

    elif action == "open_app":
        app_key = params.get("app_name", "")
        if not isinstance(app_key, str):
            return {"status": "ERROR", "message": "اسم التطبيق غير صالح."}
        app_key = app_key.strip().lower()
        rust_commands = {"notepad": "open_notepad", "calculator": "open_calculator"}
        if app_key in rust_commands:
            rust_result = execute_rust_command(rust_commands[app_key])
            if rust_result is not None:
                if rust_result.get("ok"):
                    return {"status": "SUCCESS", "message": rust_result.get("message", f"تم فتح {app_key}")}
                return {"status": "ERROR", "message": rust_result.get("message", "تعذر تنفيذ الأمر عبر Rust Core.")}
        if (app_key in SAFE_APPS and os.path.exists(SAFE_APPS[app_key])) or app_key in ["notepad", "calculator", "explorer"]:
            subprocess.Popen(SAFE_APPS[app_key])
            return {"status": "SUCCESS", "message": f"تم فتح {app_key}"}
        return {"status": "ERROR", "message": "التطبيق غير مدرج في القائمة الآمنة."}

    elif action == "check_gmail":
        token = os.environ.get("JARVIS_DEVICE_TOKEN", "")
        if len(token) < 32:
            return {"status": "ERROR", "message": "تعذر التحقق من جهاز JARVIS."}
        request = urllib.request.Request(
            "http://127.0.0.1:8000/api/gmail/messages?max_results=8",
            headers={"Authorization": f"Bearer {token}"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=20.0) as response:
                data = json.loads(response.read().decode("utf-8"))
            return {"status": "SUCCESS", "data": data}
        except urllib.error.HTTPError as exc:
            if exc.code == 400:
                return {"status": "ERROR", "message": "اربط Gmail أولاً من إعدادات JARVIS."}
            return {"status": "ERROR", "message": "تعذر قراءة رسائل Gmail."}
        except (urllib.error.URLError, TimeoutError, ValueError):
            return {"status": "ERROR", "message": "تعذر الاتصال بخدمة Gmail."}

    elif action == "lock_windows":
        rust_result = execute_rust_command("lock_windows")
        if rust_result is not None:
            return {"status": "SUCCESS" if rust_result.get("ok") else "ERROR", "message": rust_result.get("message", "تم تنفيذ أمر القفل.")}
        try:
            ctypes.windll.user32.LockWorkStation()
            return {"status": "SUCCESS", "message": "تم قفل Windows."}
        except Exception:
            return {"status": "ERROR", "message": "تعذر قفل Windows."}

    elif action == "open_website":
        url = params.get("url", "")
        parsed = urlparse(url) if isinstance(url, str) else None
        if parsed and parsed.scheme == "https" and parsed.hostname:
            webbrowser.open(url)
            return {"status": "SUCCESS", "message": f"تم فتح الرابط {url}"}
        return {"status": "ERROR", "message": "يُسمح فقط بروابط HTTPS الآمنة."}

    elif action == "open_gmail":
        webbrowser.open("https://mail.google.com/")
        return {"status": "SUCCESS", "message": "تم فتح البريد الإلكتروني."}

    elif action == "open_whatsapp":
        webbrowser.open("https://web.whatsapp.com/")
        return {"status": "SUCCESS", "message": "تم فتح واتساب."}

    return {"status": "ERROR", "message": "أمر غير معروف."}
