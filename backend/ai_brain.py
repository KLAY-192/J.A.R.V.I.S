import json
import asyncio
import os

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
استخدم الأدوات المتاحة للتحكم بالنظام أو قراءة حالة الجهاز عند الطلب.
لا تدّع تنفيذ أي إجراء إذا لم تُرجع الأداة نتيجة نجاح واضحة.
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
            "name": "open_whatsapp",
            "description": "فتح تطبيق أو موقع واتساب.",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]


class AIBrain:
    def __init__(self):
        saved_provider = get_secret("PRIMARY_PROVIDER")
        self.primary_provider = saved_provider if saved_provider in {"groq", "gemini"} else "groq"
        self.groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    async def process_message(self, user_message: str, history: list[dict]) -> dict:
        # Always try the other provider on failure. This also handles a missing
        # primary key without repeatedly calling the same provider.
        primary = self.primary_provider if self.primary_provider in {"groq", "gemini"} else "groq"
        fallback = "gemini" if primary == "groq" else "groq"
        errors = []

        for provider in (primary, fallback):
            try:
                if provider == "groq":
                    return await self._call_groq(user_message, history)
                return await self._call_gemini(user_message, history)
            except Exception as exc:
                errors.append(f"{provider}: {self._safe_error(exc)}")

        return {
            "reply": "تعذر تشغيل الذكاء الاصطناعي. تحقق من مفاتيح Groq وGoogle واتصال الإنترنت. "
                     + " | ".join(errors),
            "provider": "none",
            "tool_result": None,
        }

    @staticmethod
    def _safe_error(exc: Exception) -> str:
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
        messages = [{"role": "system", "content": JARVIS_SYSTEM_PROMPT}]
        for item in history[-10:]:
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})

        response = await client.chat.completions.create(
            model=self.groq_model,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            max_completion_tokens=700,
        )

        msg = response.choices[0].message
        if not msg.tool_calls:
            return {
                "reply": msg.content or "لم يصلني رد نصي من Groq.",
                "provider": "groq",
                "tool_result": None,
            }

        # Append the assistant tool-call message once, then one result per call.
        messages.append(msg.model_dump(exclude_none=True))
        tool_results = []
        for tool_call in msg.tool_calls:
            try:
                arguments = json.loads(tool_call.function.arguments or "{}")
                result = execute_system_tool(tool_call.function.name, arguments)
            except Exception as exc:
                result = {"success": False, "error": f"{type(exc).__name__}: {exc}"}
            tool_results.append(result)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False, default=str),
            })

        follow_up = await client.chat.completions.create(
            model=self.groq_model,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="none",
            max_completion_tokens=700,
        )
        final_text = follow_up.choices[0].message.content
        return {
            "reply": final_text or "تم تنفيذ الطلب، لكن لم يصل رد نصي إضافي.",
            "provider": "groq",
            "tool_result": tool_results,
        }

    async def _call_gemini(self, user_message: str, history: list[dict]) -> dict:
        if genai is None or types is None:
            raise RuntimeError("Google GenAI client is not installed.")

        api_key = get_secret("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("مفتاح Google Gemini API غير مضبوط في الإعدادات.")

        # Gemini uses "model" for assistant turns, while Groq uses "assistant".
        contents = []
        for item in history[-10:]:
            role = item.get("role")
            text = item.get("content")
            if role not in {"user", "assistant", "model"} or not isinstance(text, str) or not text.strip():
                continue
            contents.append({
                "role": "model" if role in {"assistant", "model"} else "user",
                "parts": [{"text": text}],
            })
        contents.append({"role": "user", "parts": [{"text": user_message}]})

        client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            system_instruction=JARVIS_SYSTEM_PROMPT,
            temperature=0.7,
            max_output_tokens=700,
        )
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.gemini_model,
            contents=contents,
            config=config,
        )
        reply = response.text
        if not reply:
            raise RuntimeError("Google Gemini returned an empty response.")
        return {"reply": reply, "provider": "gemini", "tool_result": None}
