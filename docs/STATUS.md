# J.A.R.V.I.S Blue Edition

J.A.R.V.I.S has a React/Vite interface, a FastAPI local service, and an Electron desktop shell. The added `fish-speech-main` folder contains a nested source checkout, but no model checkpoint files were found and its virtual environment does not have the required runtime installed. Speech therefore needs Fish Audio model weights and a configured runtime/server.

## Run

1. Install Node.js and Python 3.11. From PowerShell in this folder, run `npm install` once to install Electron, then run `start-desktop.ps1`. The Electron window starts the local FastAPI backend automatically.
2. Run `enable-startup.ps1` once to start the desktop app and backend when you sign in to Windows. Run `disable-startup.ps1` to remove that scheduled task.
3. To develop the UI in a browser, run `start-ui.ps1`. For a fresh Python setup, run `py -3.11 -m venv .venv`, then `\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt`.
4. Configure both a Groq key and a Google Gemini key from the settings panel. Select the preferred primary provider; J.A.R.V.I.S automatically tries the other provider if the selected provider is unavailable. Secrets are stored using the Windows credential backend when available.
5. To use the existing Fish Audio installation, start its own server with its existing environment and point the settings URL at that server. No new model or copy is installed by this project.

## Current scope

The bilingual React UI builds with `npm run build`. `npm run dist:win` builds the interface, downloads the official Python 3.11.9 embeddable runtime, installs the backend requirements into it, and creates `release/JARVIS-Blue-Edition-Setup.exe`. The packaged app uses this self-contained runtime rather than the build machine's Python installation. GitHub Actions builds Windows and Android APKs on pushes to `main`; use its manual dispatch input to publish both files to a GitHub Release. The Android app is a client: start JARVIS on a Windows computer on the same network, then enter that computer's LAN address and port 8000 in Android settings. Windows-only system controls and local credential storage are unavailable from Android.

Groq uses `openai/gpt-oss-20b`; Gemini uses `gemini-2.5-flash`. Both providers receive the recent conversation context. Groq supports the currently defined system tools; Gemini currently provides conversational fallback without tool execution. Gmail and WhatsApp currently open their official web clients; OAuth email management, message sending/reading, Windows Hello identity verification, speech recognition/wake phrase, and system tray are not implemented. Fish Audio needs model weights and a working runtime/server.
