import json
import asyncio
try:
    from groq import AsyncGroq
except ImportError:
    AsyncGroq = None
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None
from backend.security_manager import get_secret
from backend.system_control import execute_system_tool

JARVIS_SYSTEM_PROMPT = """
أنت J.A.R.V.I.S، مساعد ذكاء اصطناعي متقدم لنظام ويندوز.
تحدث باحترافية واختصار باللغة التي يخاطبك بها المستخدم (العربية أو الإنجليزية).
استخدم الأدوات المتاحة للتحكم بالنظام أو قراءة حالة الجهاز عند الطلب. عند طلب فحص البريد استخدم check_gmail؛ صلاحية البريد للقراءة فقط ولا ترسل أو تحذف أي رسالة.
"""

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_system_stats",
            "description": "فحص أداء الكمبيوتر (المعالج CPU، الذاكرة RAM، والبطارية).",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "فتح تطبيق على ويندوز مثل notepad, calculator, explorer, chrome, edge.",
            "parameters": {
                "type": "object",
                "properties": {"app_name": {"type": "string"}},
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_gmail",
            "description": "فتح البريد الإلكتروني Gmail.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_gmail",
            "description": "قراءة أحدث رسائل Gmail باستخدام صلاحية القراءة فقط وعرض المرسل والعنوان والمقتطف.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_whatsapp",
            "description": "فتح تطبيق أو موقع واتساب.",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]

class AIBrain:
    def __init__(self):
        self.primary_provider = "groq"
        self.fallback_provider = "gemini"
        # The former Llama 3.3 model was deprecated; GPT-OSS 20B is Groq's faster replacement.
        self.groq_model = "openai/gpt-oss-20b"
        self.gemini_model = "gemini-3.5-flash-lite"

    async def process_message(self, user_message: str, history: list[dict]) -> dict:
        errors = []
        try:
            if self.primary_provider == "groq":
                return await self._call_groq(user_message, history)
            return await self._call_gemini(user_message, history)
        except Exception as exc:
            errors.append(f"{self.primary_provider}: {self._safe_error(exc)}")
            try:
                if self.fallback_provider == "gemini":
                    return await self._call_gemini(user_message, history)
                return await self._call_groq(user_message, history)
            except Exception as fallback_exc:
                errors.append(f"fallback: {self._safe_error(fallback_exc)}")
                return {"reply": "تعذر تشغيل الذكاء الاصطناعي: " + " | ".join(errors), "provider": "none"}

    @staticmethod
    def _safe_error(exc: Exception) -> str:
        # Provider exceptions sometimes include request details. Never return the
        # submitted credential or a request URL/query string to the UI.
        message = str(exc).replace("\n", " ")[:300]
        for secret_name in ("GROQ_API_KEY", "GEMINI_API_KEY"):
            secret = get_secret(secret_name)
            if secret:
                message = message.replace(secret, "[hidden]")
        return f"{type(exc).__name__}: {message}"

    async def _call_groq(self, user_message: str, history: list[dict]) -> dict:
        if AsyncGroq is None:
            raise RuntimeError("Groq client is not installed.")
        api_key = get_secret("GROQ_API_KEY")
        if not api_key:
            raise ValueError("مفتاح Groq API غير مضبوط في الإعدادات.")

        client = AsyncGroq(api_key=api_key)
        messages = [{"role": "system", "content": JARVIS_SYSTEM_PROMPT}] + history + [{"role": "user", "content": user_message}]

        response = await client.chat.completions.create(
            model=self.groq_model,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            max_completion_tokens=512,
        )

        msg = response.choices[0].message
        tool_result = None

        if msg.tool_calls:
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments or "{}")
                tool_result = execute_system_tool(tc.function.name, args)
                messages.append(msg)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(tool_result, ensure_ascii=False)
                })
            follow_up = await client.chat.completions.create(model=self.groq_model, messages=messages)
            return {"reply": follow_up.choices[0].message.content, "provider": "groq", "tool_result": tool_result}

        return {"reply": msg.content, "provider": "groq", "tool_result": None}

    async def _call_gemini(self, user_message: str, history: list[dict]) -> dict:
        if genai is None:
            raise RuntimeError("Google GenAI client is not installed.")
        api_key = get_secret("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("مفتاح Gemini API غير مضبوط في الإعدادات.")

        client = genai.Client(api_key=api_key)
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.gemini_model,
            contents=user_message,
            config=types.GenerateContentConfig(system_instruction=JARVIS_SYSTEM_PROMPT),
        )
        return {"reply": response.text, "provider": "gemini", "tool_result": None}
