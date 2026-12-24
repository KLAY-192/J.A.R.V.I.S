use anyhow::{anyhow, bail, Result};
use reqwest::blocking::Client;
use serde_json::{json, Value};
use std::time::Duration;

pub fn ask(provider: &str, api_key: &str, prompt: &str) -> Result<String> {
    if api_key.trim().is_empty() { bail!("أضف مفتاح مزود الذكاء الاصطناعي في إعدادات Windows أولاً."); }
    let client = Client::builder().timeout(Duration::from_secs(45)).build()?;
    let response = if provider == "Gemini" {
        client.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent")
            .query(&[("key", api_key)])
            .json(&json!({
                "systemInstruction": {"parts": [{"text": "أنت J.A.R.V.I.S، مساعد عملي. أجب بلغة المستخدم وباختصار، ولا تنفذ إلا الأوامر الآمنة المسموحة."}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}]
            })).send()?
    } else {
        client.post("https://api.groq.com/openai/v1/chat/completions").bearer_auth(api_key)
            .json(&json!({
                "model": "openai/gpt-oss-20b",
                "messages": [
                    {"role": "system", "content": "You are J.A.R.V.I.S. Reply in the user's language. Be concise and never claim an action ran unless the Rust app confirms it."},
                    {"role": "user", "content": prompt}
                ],
                "max_completion_tokens": 700
            })).send()?
    };
    let status = response.status();
    let body: Value = response.json().unwrap_or(Value::Null);
    if !status.is_success() {
        let message = body.pointer("/error/message").and_then(Value::as_str).unwrap_or("Provider request failed");
        bail!("خدمة الذكاء الاصطناعي رفضت الطلب (HTTP {}). {}", status.as_u16(), message);
    }
    let text = if provider == "Gemini" {
        body.pointer("/candidates/0/content/parts/0/text").and_then(Value::as_str)
    } else {
        body.pointer("/choices/0/message/content").and_then(Value::as_str)
    };
    text.map(str::to_owned).ok_or_else(|| anyhow!("لم يرجع مزود الذكاء رداً نصياً صالحاً."))
}

pub fn ask_remote(server_url: &str, token: &str, prompt: &str) -> Result<String> {
    if server_url.trim().is_empty() || token.len() < 32 {
        bail!("أدخل عنوان Windows ورمز الاقتران الصحيح في إعدادات الجوال.");
    }
    let response = Client::builder().timeout(Duration::from_secs(60)).build()?
        .post(format!("{}/api/chat", server_url.trim_end_matches('/')))
        .bearer_auth(token).json(&json!({"message": prompt})).send()?;
    let status = response.status();
    let body: Value = response.json().unwrap_or(Value::Null);
    if !status.is_success() {
        bail!("تعذر الاتصال بجهاز Windows (HTTP {}). تحقق من العنوان ورمز الاقتران.", status.as_u16());
    }
    body.get("reply").and_then(Value::as_str).map(str::to_owned)
        .ok_or_else(|| anyhow!("استجابة جهاز Windows غير صالحة."))
}
