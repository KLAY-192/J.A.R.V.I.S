# J.A.R.V.I.S Blue Edition

J.A.R.V.I.S has a React/Vite interface, a FastAPI local service, and an Electron desktop shell. The added `fish-speech-main` folder contains a nested source checkout, but no model checkpoint files were found and its virtual environment does not have the required runtime installed. Speech therefore needs Fish Audio model weights and a configured runtime/server.

## Run

1. Install Node.js and Python 3.11. From PowerShell in this folder, run `npm install` once to install Electron, then run `start-desktop.ps1`. The Electron window starts the local FastAPI backend automatically.
2. Run `enable-startup.ps1` once to start the desktop app and backend when you sign in to Windows. Run `disable-startup.ps1` to remove that scheduled task.
3. To develop the UI in a browser, run `start-ui.ps1`. For a fresh Python setup, run `py -3.11 -m venv .venv`, then `\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt`.
4. Configure a Groq or Gemini key from the settings panel. Secrets are stored using the Windows credential backend when available.
5. To use the existing Fish Audio installation, start its own server with its existing environment and point the settings URL at that server. No new model or copy is installed by this project.

## Current scope

The bilingual React UI builds with `npm run build`. A Windows installer was generated at `release/JARVIS-Blue-Edition-Setup.exe` using Electron 35.7.5. The installer includes the current `.venv`; its `pyvenv.cfg` points to the Python 3.11 installation on the build machine, so this package is tied to that machine's Python installation and is not yet a portable distribution for arbitrary PCs. Rebuild with `npm run dist:win` after preparing `.venv`.

Groq uses `openai/gpt-oss-20b`, the faster replacement Groq documents for deprecated Llama models. Gmail and WhatsApp currently open their official web clients; OAuth email management, message sending/reading, Windows Hello identity verification, speech recognition/wake phrase, and system tray are not implemented. Fish Audio needs model weights and a working runtime/server.
