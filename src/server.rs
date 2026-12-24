use crate::{ai, storage::Settings, system};
use axum::{extract::State, http::{HeaderMap, StatusCode}, routing::{get, post}, Json, Router};
use serde::{Deserialize, Serialize};
use std::{net::SocketAddr, sync::{Arc, RwLock}, thread};
use subtle::ConstantTimeEq;
use tokio::net::TcpListener;

#[derive(Clone)]
pub struct AppState { pub settings: Arc<RwLock<Settings>>, pub token: Arc<String> }
#[derive(Deserialize)]
struct ChatRequest { message: String }
#[derive(Deserialize)]
struct CommandRequest { command: String }
#[derive(Serialize)]
struct ChatResponse { reply: String }

fn authorized(headers: &HeaderMap, state: &AppState) -> bool {
    let Some(value) = headers.get("authorization").and_then(|v| v.to_str().ok()) else { return false; };
    let Some(token) = value.strip_prefix("Bearer ") else { return false; };
    bool::from(token.as_bytes().ct_eq(state.token.as_bytes()))
}
async fn health() -> &'static str { "JARVIS Rust service online" }

async fn chat(State(state): State<AppState>, headers: HeaderMap, Json(request): Json<ChatRequest>)
    -> Result<Json<ChatResponse>, StatusCode>
{
    if !authorized(&headers, &state) { return Err(StatusCode::UNAUTHORIZED); }
    if request.message.trim().is_empty() || request.message.len() > 12_000 { return Err(StatusCode::BAD_REQUEST); }
    let config = state.settings.read().expect("settings lock poisoned").clone();
    let reply = tokio::task::spawn_blocking(move || ai::ask(&config.provider, &config.api_key(), &request.message))
        .await.map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?
        .map_err(|_| StatusCode::BAD_GATEWAY)?;
    Ok(Json(ChatResponse { reply }))
}
async fn status(State(state): State<AppState>, headers: HeaderMap)
    -> Result<Json<serde_json::Value>, StatusCode>
{
    if !authorized(&headers, &state) { return Err(StatusCode::UNAUTHORIZED); }
    let config = state.settings.read().expect("settings lock poisoned");
    let (cpu, ram) = system::stats();
    Ok(Json(serde_json::json!({"online": true, "provider": config.provider, "cpu": cpu, "ram": ram, "runtime": "rust"})))
}
async fn command(State(state): State<AppState>, headers: HeaderMap, Json(request): Json<CommandRequest>)
    -> Result<Json<serde_json::Value>, StatusCode>
{
    if !authorized(&headers, &state) { return Err(StatusCode::UNAUTHORIZED); }
    match system::execute(&request.command) {
        Ok(message) => Ok(Json(serde_json::json!({"ok": true, "message": message}))),
        Err(message) => Ok(Json(serde_json::json!({"ok": false, "message": message}))),
    }
}
pub fn spawn(state: AppState) {
    thread::spawn(move || {
        let runtime = match tokio::runtime::Builder::new_multi_thread().enable_all().build() {
            Ok(value) => value,
            Err(error) => { eprintln!("JARVIS server runtime failed: {error}"); return; }
        };
        runtime.block_on(async move {
            let app = Router::new().route("/health", get(health)).route("/api/chat", post(chat))
                .route("/api/status", get(status)).route("/api/command", post(command)).with_state(state);
            let address = SocketAddr::from(([0, 0, 0, 0], 8765));
            match TcpListener::bind(address).await {
                Ok(listener) => if let Err(error) = axum::serve(listener, app).await { eprintln!("JARVIS LAN service stopped: {error}"); },
                Err(error) => eprintln!("JARVIS cannot bind LAN port 8765: {error}"),
            }
        });
    });
}
