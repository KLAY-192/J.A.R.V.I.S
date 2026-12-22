# Device pairing and API security

## Current implementation

- The Windows backend exposes `POST /api/pair` as the sole unauthenticated bootstrap route.
- Generate a one-time code on the Windows host with `python -m backend.pairing_code`.
- Enter that code in the trusted mobile client. The code expires after five minutes and is consumed after one successful pairing.
- The mobile client must retain the returned `device_id` and `device_token` in Android Keystore-backed storage and send them as `X-JARVIS-Device-ID` and `X-JARVIS-Device-Token` on every HTTP request.
- The WebSocket client must send a first JSON message containing `device_id` and `device_token`; the server authenticates before sending telemetry.
- Device tokens are returned once. Only HMAC-SHA256 token digests are stored in the device registry; the HMAC key is held in the Windows credential store.
- A device can be revoked by calling `revoke_device(device_id)` from trusted local administration code.

## Important deployment boundary

This commit adds application authentication, not transport encryption. Do not expose the FastAPI port directly to the public internet. For remote access, put the backend behind a private overlay network (for example, a user-controlled VPN) and TLS termination, and restrict inbound firewall access. Do not send pairing codes or device tokens over untrusted public Wi-Fi or plain-HTTP internet connections.

## Mobile integration still required

The Android app now has a native AES-GCM vault backed by a non-exportable Android Keystore key, plus UI/API/WebSocket wiring for one-time pairing. The Android client still requires a full build and device-level verification before this branch can be considered releasable.


## Build environment
The Android build uses Android Gradle Plugin 8.7.3 with Gradle 8.9. The Capacitor Android project is included explicitly from the npm-installed Capacitor package.
