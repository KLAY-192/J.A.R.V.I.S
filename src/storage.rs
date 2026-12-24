use anyhow::Result;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;

#[derive(Clone, Default)]
pub struct Settings {
    pub provider: String,
    pub groq_api_key: String,
    pub gemini_api_key: String,
    pub server_url: String,
    pub device_token: String,
}
impl Settings {
    pub fn api_key(&self) -> String {
        if self.provider == "Gemini" { self.gemini_api_key.clone() } else { self.groq_api_key.clone() }
    }
}
#[derive(Serialize, Deserialize, Default)]
struct PersistedSettings { provider: String, server_url: String, device_token: String }

fn config_path() -> PathBuf {
    dirs::config_dir().unwrap_or_else(std::env::temp_dir).join("JARVIS").join("settings.json")
}
pub fn load_settings() -> Settings {
    let saved: PersistedSettings = fs::read(config_path()).ok()
        .and_then(|bytes| serde_json::from_slice(&bytes).ok()).unwrap_or_default();
    #[cfg(windows)]
    let (groq_api_key, gemini_api_key) = (read_secret("GROQ_API_KEY"), read_secret("GEMINI_API_KEY"));
    #[cfg(not(windows))]
    let (groq_api_key, gemini_api_key) = (String::new(), String::new());
    Settings {
        provider: if saved.provider == "Gemini" { "Gemini".into() } else { "Groq".into() },
        groq_api_key, gemini_api_key, server_url: saved.server_url, device_token: saved.device_token,
    }
}
pub fn save_settings(settings: &Settings) -> Result<()> {
    let path = config_path();
    if let Some(parent) = path.parent() { fs::create_dir_all(parent)?; }
    fs::write(path, serde_json::to_vec_pretty(&PersistedSettings {
        provider: settings.provider.clone(),
        server_url: settings.server_url.clone(),
        device_token: settings.device_token.clone(),
    })?)?;
    #[cfg(windows)]
    {
        if !settings.groq_api_key.is_empty() { write_secret("GROQ_API_KEY", &settings.groq_api_key)?; }
        if !settings.gemini_api_key.is_empty() { write_secret("GEMINI_API_KEY", &settings.gemini_api_key)?; }
    }
    Ok(())
}
pub fn append_message(role: &str, content: &str) {
    let Some(base) = dirs::data_local_dir() else { return };
    let directory = base.join("JARVIS");
    if fs::create_dir_all(&directory).is_err() { return; }
    if let Ok(connection) = rusqlite::Connection::open(directory.join("history.sqlite3")) {
        let _ = connection.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)", []);
        let _ = connection.execute("INSERT INTO messages (role, content) VALUES (?1, ?2)", rusqlite::params![role, content]);
    }
}
#[cfg(windows)]
fn read_secret(name: &str) -> String {
    keyring::Entry::new("JARVIS_BLUE_EDITION", name).and_then(|entry| entry.get_password()).unwrap_or_default()
}
#[cfg(windows)]
fn write_secret(name: &str, value: &str) -> Result<()> {
    keyring::Entry::new("JARVIS_BLUE_EDITION", name)?.set_password(value)?;
    Ok(())
}
