# JARVIS Rust Core Roadmap

## Implemented in bootstrap

- Rust/Axum service.
- Bearer-token authentication with a 32-character minimum secret.
- Loopback-only default bind.
- Health and authenticated status endpoints.
- Explicit Windows command allow-list (Notepad, Calculator, browser, workstation lock).
- No arbitrary shell execution.
- Groq and Google AI are the planned AI providers; OpenRouter is excluded.

## Next integration milestones

1. Start and supervise the Rust core from the Windows desktop shell.
2. Add device pairing and store the device token in the OS credential store.
3. Connect the Android app to the paired Windows core over a private, encrypted connection.
4. Add speech-to-text and text-to-speech on both clients.
5. Add Groq and Google AI adapters with server-side API-key storage.
6. Add Gmail OAuth with read-only scopes first; request send permissions separately.
7. Add a consent/confirmation step for destructive or externally visible actions.
8. Add Wake-on-LAN support where the PC firmware, network adapter, and router support it.

A PC that is fully powered off cannot run its own JARVIS service. Wake-on-LAN must be sent by another device on the local network or a configured network device; it cannot be guaranteed over every internet connection.
