mod ai;
mod server;
mod storage;
mod system;
slint::include_modules!();
use anyhow::Result;
use slint::{ComponentHandle, SharedString, Weak};
use std::sync::{Arc, Mutex, RwLock};
use std::{thread, time::Duration};
use uuid::Uuid;

fn append_transcript(log: &Arc<Mutex<String>>, ui: &Weak<MainWindow>, role: &str, message: &str) {
    let snapshot = {
        let mut value = log.lock().expect("transcript lock poisoned");
        if !value.is_empty() { value.push_str("\n\n"); }
        value.push_str(role);
        value.push_str("\n");
        value.push_str(message);
        value.clone()
    };
    let weak = ui.clone();
    let _ = slint::invoke_from_event_loop(move || {
        if let Some(window) = weak.upgrade() { window.set_transcript(SharedString::from(snapshot)); }
    });
}

pub fn run_app() -> Result<()> {
    let settings = storage::load_settings();
    let shared = Arc::new(RwLock::new(settings.clone()));
    let token = format!("{}{}", Uuid::new_v4().simple(), Uuid::new_v4().simple());
    #[cfg(target_os = "windows")]
    server::spawn(server::AppState { settings: shared.clone(), token: Arc::new(token.clone()) });

    let window = MainWindow::new()?;
    let transcript = Arc::new(Mutex::new(String::new()));
    window.set_provider(SharedString::from(settings.provider.clone()));
    window.set_groq_api_key(SharedString::from(settings.groq_api_key.clone()));
    window.set_gemini_api_key(SharedString::from(settings.gemini_api_key.clone()));
    window.set_server_url(SharedString::from(settings.server_url.clone()));
    window.set_device_token(SharedString::from(settings.device_token.clone()));

    #[cfg(target_os = "windows")]
    {
        let ip = local_ip_address::local_ip().map(|v| v.to_string()).unwrap_or_else(|_| "127.0.0.1".into());
        window.set_pairing_url(SharedString::from(format!("http://{ip}:8765")));
        window.set_pairing_token(SharedString::from(token));
        window.set_status(SharedString::from("RUST CORE ONLINE · LAN PAIRING READY"));
    }
    #[cfg(target_os = "android")]
    window.set_status(SharedString::from("ANDROID NATIVE · CONNECT TO WINDOWS"));

    let save_state = shared.clone();
    let save_weak = window.as_weak();
    window.on_save_settings(move |provider, groq, gemini, server_url, device_token| {
        let mut config = save_state.write().expect("settings lock poisoned");
        config.provider = if provider.as_str() == "Gemini" { "Gemini".into() } else { "Groq".into() };
        if !groq.is_empty() { config.groq_api_key = groq.to_string(); }
        if !gemini.is_empty() { config.gemini_api_key = gemini.to_string(); }
        config.server_url = server_url.to_string().trim_end_matches('/').to_string();
        config.device_token = device_token.to_string();
        let result = storage::save_settings(&config);
        drop(config);
        if let Some(window) = save_weak.upgrade() {
            window.set_status(SharedString::from(if result.is_ok() { "SETTINGS SAVED" } else { "SETTINGS SAVE FAILED" }));
        }
    });

    let chat_state = shared.clone();
    let chat_log = transcript.clone();
    let chat_weak = window.as_weak();
    window.on_send_message(move |message| {
        let prompt = message.to_string();
        if prompt.trim().is_empty() { return; }
        append_transcript(&chat_log, &chat_weak, "YOU", &prompt);
        let state = chat_state.clone();
        let log = chat_log.clone();
        let weak = chat_weak.clone();
        thread::spawn(move || {
            let config = state.read().expect("settings lock poisoned").clone();
            let result = if cfg!(target_os = "android") {
                ai::ask_remote(&config.server_url, &config.device_token, &prompt)
            } else {
                ai::ask(&config.provider, &config.api_key(), &prompt)
            };
            let reply = result.unwrap_or_else(|error| format!("تعذر تنفيذ الطلب: {error}"));
            storage::append_message("user", &prompt);
            storage::append_message("assistant", &reply);
            append_transcript(&log, &weak, "J.A.R.V.I.S", &reply);
            let status_weak = weak.clone();
            let _ = slint::invoke_from_event_loop(move || {
                if let Some(window) = status_weak.upgrade() { window.set_status(SharedString::from("READY")); }
            });
        });
    });

    window.on_open_notepad(|| { let _ = system::execute("open_notepad"); });
    window.on_open_calculator(|| { let _ = system::execute("open_calculator"); });
    window.on_lock_windows(|| { let _ = system::execute("lock_windows"); });

    let stats_weak = window.as_weak();
    thread::spawn(move || loop {
        let (cpu, ram) = system::stats();
        let weak = stats_weak.clone();
        let _ = slint::invoke_from_event_loop(move || {
            if let Some(window) = weak.upgrade() {
                window.set_cpu_text(SharedString::from(cpu));
                window.set_ram_text(SharedString::from(ram));
            }
        });
        thread::sleep(Duration::from_secs(2));
    });
    window.run()?;
    Ok(())
}

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    slint::android::init(app).expect("Slint Android initialization failed");
    if let Err(error) = run_app() { eprintln!("JARVIS startup failed: {error:#}"); }
}
