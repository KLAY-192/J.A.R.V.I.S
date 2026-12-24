# JARVIS Rust Core

This crate is the first Rust-native service layer for the existing JARVIS Android/Windows clients.

## Current endpoints

- `GET /health` — public health check.
- `GET /api/status` — authenticated service status.
- `POST /api/command` — authenticated, allow-listed Windows actions.

Supported command identifiers:

- `open_notepad`
- `open_calculator`
- `open_browser`
- `lock_windows`

The API deliberately does not execute arbitrary shell strings. Additional actions must be added as explicit, reviewed command identifiers.

## Run on Windows

PowerShell:

```powershell
$bytes = New-Object byte[] 48
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
$env:JARVIS_DEVICE_TOKEN = [Convert]::ToBase64String($bytes)
$env:JARVIS_BIND = "127.0.0.1:8765"
cargo run --release
```

The default bind address is loopback-only. Do not expose this service directly to the public internet. Remote access should use an authenticated private network tunnel and TLS. The Android client integration and pairing UI are the next integration step.

## AI providers

The intended providers are Groq and Google AI. OpenRouter is intentionally not part of this crate or its configuration.
