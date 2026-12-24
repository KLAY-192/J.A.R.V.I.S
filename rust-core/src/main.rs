use axum::{
    extract::State,
    http::{header, HeaderMap, HeaderValue, Method, StatusCode},
    response::IntoResponse,
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use std::{env, process::Command, sync::Arc};
use subtle::ConstantTimeEq;
use tokio::net::TcpListener;
use tower_http::{cors::CorsLayer, trace::TraceLayer};
use tracing::{error, info};

#[derive(Clone)]
struct AppState {
    token: Arc<String>,
}

#[derive(Serialize)]
struct Health {
    status: &'static str,
    service: &'static str,
    version: &'static str,
}

#[derive(Serialize)]
struct ApiError {
    error: &'static str,
}

#[derive(Deserialize)]
struct CommandRequest {
    command: String,
}

#[derive(Serialize)]
struct CommandResponse {
    ok: bool,
    message: String,
}

fn authorized(headers: &HeaderMap, state: &AppState) -> bool {
    let Some(value) = headers.get(axum::http::header::AUTHORIZATION) else {
        return false;
    };
    let Ok(value) = value.to_str() else {
        return false;
    };
    let Some(token) = value.strip_prefix("Bearer ") else {
        return false;
    };
    !state.token.is_empty() && bool::from(token.as_bytes().ct_eq(state.token.as_bytes()))
}

async fn health() -> Json<Health> {
    Json(Health {
        status: "ok",
        service: "jarvis-rust-core",
        version: env!("CARGO_PKG_VERSION"),
    })
}

async fn status(State(state): State<AppState>, headers: HeaderMap) -> impl IntoResponse {
    if !authorized(&headers, &state) {
        return (StatusCode::UNAUTHORIZED, Json(ApiError { error: "unauthorized" })).into_response();
    }
    let platform = env::consts::OS;
    (StatusCode::OK, Json(serde_json::json!({
        "online": true,
        "service": "jarvis-rust-core",
        "platform": platform,
        "ai_providers": ["groq", "google"],
        "openrouter": false
    }))).into_response()
}

async fn command(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(request): Json<CommandRequest>,
) -> impl IntoResponse {
    if !authorized(&headers, &state) {
        return (StatusCode::UNAUTHORIZED, Json(ApiError { error: "unauthorized" })).into_response();
    }

    let result = match request.command.as_str() {
        "open_notepad" => launch("notepad.exe"),
        "open_calculator" => launch("calc.exe"),
        "open_browser" => launch("https://www.google.com"),
        "lock_windows" => lock_windows(),
        _ => Err("الأمر غير مدعوم أو يحتاج تكاملاً إضافياً.".to_string()),
    };

    match result {
        Ok(message) => (StatusCode::OK, Json(CommandResponse { ok: true, message })).into_response(),
        Err(message) => (StatusCode::BAD_REQUEST, Json(CommandResponse { ok: false, message })).into_response(),
    }
}

#[cfg(target_os = "windows")]
fn launch(target: &str) -> Result<String, String> {
    if target.starts_with("https://") {
        Command::new("cmd")
            .args(["/C", "start", "", target])
            .spawn()
            .map_err(|_| "تعذر فتح المتصفح.".to_string())?;
    } else {
        Command::new(target)
            .spawn()
            .map_err(|_| "تعذر تشغيل التطبيق.".to_string())?;
    }
    Ok("تم إرسال أمر التشغيل إلى Windows.".to_string())
}

#[cfg(not(target_os = "windows"))]
fn launch(_target: &str) -> Result<String, String> {
    Err("أوامر سطح المكتب هذه متاحة على Windows فقط.".to_string())
}

#[cfg(target_os = "windows")]
fn lock_windows() -> Result<String, String> {
    Command::new("rundll32.exe")
        .args(["user32.dll,LockWorkStation"])
        .spawn()
        .map_err(|_| "تعذر قفل جلسة Windows.".to_string())?;
    Ok("تم إرسال أمر قفل Windows.".to_string())
}

#[cfg(not(target_os = "windows"))]
fn lock_windows() -> Result<String, String> {
    Err("قفل Windows متاح على Windows فقط.".to_string())
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter(env::var("RUST_LOG").unwrap_or_else(|_| "jarvis_core=info,tower_http=info".into()))
        .init();

    let token = env::var("JARVIS_DEVICE_TOKEN")
        .map_err(|_| anyhow::anyhow!("Set JARVIS_DEVICE_TOKEN to a long random secret before starting JARVIS."))?;
    if token.len() < 32 {
        anyhow::bail!("JARVIS_DEVICE_TOKEN must contain at least 32 characters.");
    }

    let state = AppState { token: Arc::new(token) };
    let app = Router::new()
        .route("/health", get(health))
        .route("/api/status", get(status))
        .route("/api/command", post(command))
        .with_state(state)
        .layer(
            CorsLayer::new()
                .allow_origin([
                    HeaderValue::from_static("http://localhost:5173"),
                    HeaderValue::from_static("https://localhost"),
                    HeaderValue::from_static("capacitor://localhost"),
                ])
                .allow_methods([Method::GET, Method::POST])
                .allow_headers([header::AUTHORIZATION, header::CONTENT_TYPE]),
        )
        .layer(TraceLayer::new_for_http());

    let address = env::var("JARVIS_BIND").unwrap_or_else(|_| "127.0.0.1:8765".into());
    let listener = TcpListener::bind(&address).await?;
    info!("JARVIS Rust Core listening on {address}");
    if let Err(err) = axum::serve(listener, app).await {
        error!("server error: {err}");
        return Err(err.into());
    }
    Ok(())
}
