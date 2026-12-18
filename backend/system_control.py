import os
import subprocess
import webbrowser
import psutil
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
        if (app_key in SAFE_APPS and os.path.exists(SAFE_APPS[app_key])) or app_key in ["notepad", "calculator", "explorer"]:
            subprocess.Popen(SAFE_APPS[app_key])
            return {"status": "SUCCESS", "message": f"تم فتح {app_key}"}
        return {"status": "ERROR", "message": "التطبيق غير مدرج في القائمة الآمنة."}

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
