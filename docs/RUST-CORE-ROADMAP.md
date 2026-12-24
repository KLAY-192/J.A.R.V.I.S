# JARVIS Rust Core

## Current implementation

- Rust/Axum Windows command service under `rust-core/`.
- Token-authenticated status and command endpoints; constant-time token comparison.
- Loopback-only Rust listener by default.
- Explicit command allow-list; arbitrary shell strings are never executed.
- Electron starts and supervises the Rust executable when packaged.
- Python AI/backend bridge forwards supported Windows actions to Rust Core.
- Existing React/Capacitor Android client pairs to the Windows backend using a private token.
- Groq and Google Gemini remain the AI providers; OpenRouter is not included.

## Supported Rust commands

- `open_notepad`
- `open_calculator`
- `open_browser`
- `lock_windows`

The Python service remains responsible for AI provider calls, camera/vision, and Fish Audio integration. The Android app is a Capacitor client, not a Rust-native Android binary.

## Build

On Windows with stable Rust installed:

```powershell
npm ci
npm run build
npm run build:rust:win
```

The Windows installer script builds the Rust sidecar and bundles it under `resources/runtime/bin`.

## Remaining milestones

1. Complete and verify Android APK and Windows installer CI.
2. Add Gmail OAuth with read-only scopes first; sending mail requires a separate explicit confirmation.
3. Add native speech recognition on Android; current voice input uses browser speech recognition where supported, with keyboard dictation as fallback.
4. Add optional Wake-on-LAN configuration and test it against the actual router, BIOS, and network adapter.
5. Use a private encrypted VPN for access away from the home network. Do not port-forward the service directly to the public internet.

A PC that is fully powered off cannot run its own JARVIS service. Wake-on-LAN must be sent by another device on the local network or a configured network device.
