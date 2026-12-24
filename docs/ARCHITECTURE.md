# Native Rust architecture

This branch replaces the web/Electron/Python architecture with a native Slint UI compiled for Windows and Android.

- Desktop UI: Slint + Rust.
- Android UI: Slint + Rust cdylib through Android NativeActivity.
- AI: direct HTTPS calls from Rust to Groq or Gemini.
- LAN API: Axum on Windows, port 8765, random bearer-token authentication.
- Persistence: SQLite message history; Windows API keys use Credential Manager.
- System actions: fixed allow-list; no arbitrary shell endpoint.

Same-Wi-Fi pairing works without VPN. Off-network access requires a separately hosted encrypted relay. Direct public exposure of the LAN service is not supported.
