# J.A.R.V.I.S Unified Control — Implementation Roadmap

## Decision

Build on the existing `KLAY-192/J.A.R.V.I.S` repository. Do not create a parallel project.

The target is one Android control app that can operate:
- The paired Windows 11 computer through the existing Python/FastAPI agent.
- The Android phone itself through Android-supported APIs and explicitly granted permissions.

Connectivity must support both:
- **Local:** direct connection over the same trusted Wi-Fi/LAN.
- **Remote:** a private encrypted overlay network (WireGuard/Tailscale-style) or an authenticated relay. Do not expose the FastAPI port directly to the public internet.

## Existing implementation found

- React + Vite UI in `src/`.
- Capacitor Android wrapper already exists in `android/`.
- Electron desktop wrapper exists in `desktop/`.
- FastAPI backend exists in `backend/main.py`.
- Windows system actions are in `backend/system_control.py`.
- AI providers currently include Groq and Gemini in `backend/ai_brain.py`.
- `start-backend.ps1` binds the API to `127.0.0.1:8000`, so Android cannot currently reach it over LAN.
- The current API and telemetry WebSocket do not have device authentication. The settings, chat, camera, lock and telemetry endpoints must not be exposed to LAN/Internet until authentication is added.
- The current Android manifest allows cleartext traffic. Production remote connections must use TLS; local development can use a controlled LAN-only configuration.

## Target architecture

1. **Android app:** retain Capacitor/React UI; add a small native Android bridge only where Android APIs are required.
2. **Windows agent:** retain FastAPI/Python and the existing system integration.
3. **Command broker:** typed, allow-listed actions with schema validation, per-action risk levels, execution timeouts, audit results, and explicit confirmation for sensitive changes.
4. **AI router:** provider abstraction for Groq, Google Gemini, and OpenRouter-compatible APIs. The model may propose a typed action but must never execute arbitrary generated shell/code.
5. **Transport:** local LAN mode plus remote private-network mode. WebSocket telemetry must use the same authentication as HTTP.
6. **Pairing and secrets:** one-time pairing code/QR, per-device revocable credentials, Android Keystore, and Windows Credential Manager. Never store API keys in the web UI's localStorage or commit secrets.
7. **Android control:** use official Android intents/APIs where possible. Accessibility automation and notification access are optional, user-enabled capabilities with visible status. Android permissions and OS restrictions cannot be bypassed.

## Delivery phases

### Phase 1 — Security foundation (first)
- Add device pairing and authentication to every HTTP and WebSocket route.
- Reject unauthenticated requests; protect settings and AI credentials.
- Keep the backend loopback-only until authentication and transport tests pass.
- Add request limits, origin checks, and audit logging without logging secrets.
- Ensure high-risk operations require a separate confirmation step.

### Phase 2 — Windows control
- Add safe allow-listed actions: app launch, system status, volume/media controls, window actions, and approved file operations.
- Remove any route that treats model-generated text as an unrestricted PowerShell command.
- Return structured success/failure results and timeouts.

### Phase 3 — Android control
- Add native bridge actions for opening apps, volume/brightness controls where Android permits, battery/device status, and user-approved notification/Accessibility integrations.
- Keep permission prompts transparent and reversible.

### Phase 4 — Local + remote connectivity
- Discover or configure the Windows agent on the local network.
- Support remote access over a private encrypted network or authenticated relay.
- Do not use unauthenticated port forwarding.

### Phase 5 — AI, voice, and release
- Add OpenRouter provider support alongside Groq/Gemini.
- Add speech input/output and command confirmation summaries.
- Build and test Android APK and Windows installer.

## Acceptance criteria

- No control endpoint or WebSocket accepts an unpaired device.
- A revoked device immediately loses access.
- LAN and remote connections are encrypted/authenticated.
- Android controls only operate within granted Android permissions.
- Every command reports a verified result; errors are not reported as success.
- Sensitive actions require a clear confirmation showing the exact action and target.
- No arbitrary model-generated shell execution.
- Build checks pass before publishing an APK or installer.

## Current status

- [x] Located the existing repository and inspected its app/backend structure.
- [x] Created the isolated feature branch `feature/unified-control-foundation`.
- [ ] Implement device authentication and pairing.
- [ ] Implement safe typed control actions.
- [ ] Implement Android native controls.
- [ ] Implement local and remote transport.
- [ ] Build and test APK/Windows installer.
