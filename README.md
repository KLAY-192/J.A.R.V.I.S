# J.A.R.V.I.S — Native Rust Edition

J.A.R.V.I.S is rebuilt as a native Rust application for Windows and Android.

## Technology
- Rust application logic and services.
- Slint native UI (no browser UI, WebView, React, Electron, or Capacitor).
- Windows desktop executable built with Cargo.
- Android NativeActivity loading the Rust cdylib.
- Groq and Google Gemini HTTPS APIs through Rust reqwest.
- SQLite conversation persistence.
- Windows API keys stored through Windows Credential Manager.
- Axum LAN service for pairing an Android client with the Windows host.

## Windows build
Install stable Rust and Windows C++ build tools:
```powershell
cargo fmt --all -- --check
cargo test
cargo build --release --bin jarvis
```
Executable: `target/release/jarvis.exe`.

## Android build
Install Android SDK/NDK r30+, Java 21, Rust target `aarch64-linux-android`, and `cargo-ndk`:
```bash
rustup target add aarch64-linux-android
cargo install cargo-ndk
cargo ndk -t arm64-v8a -o android/app/src/main/jniLibs build --release --lib
cd android && gradle assembleDebug
```
APK: `android/app/build/outputs/apk/debug/app-debug.apk`.

## Pairing without a VPN
Windows runs the Rust LAN service on port 8765 and displays its URL plus a random bearer token. Enter both in the Android pairing fields. Both devices must use the same Wi-Fi. Allow J.A.R.V.I.S through Windows Firewall on Private networks.

LAN pairing does not require a VPN. Access from outside the home requires a hosted encrypted relay; that relay is not deployed by this repository yet. Never expose port 8765 directly to the public internet.

## Not yet ported
Native speech recognition/TTS, camera hand tracking, Gmail OAuth, and the hosted internet relay still need Rust implementations. They are not claimed as completed.
