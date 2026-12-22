# Windows host and mobile connection

## Start the Windows backend

1. Install Python 3.11 or newer.
2. Open PowerShell as Administrator in the repository folder.
3. Run Set-ExecutionPolicy -Scope Process Bypass if this session blocks local scripts.
4. Run .\start-backend.ps1 -InstallDependencies once. Later runs can omit the switch.
5. Keep the terminal open. It prints the PC LAN addresses and a one-time pairing code.

The launcher binds FastAPI to the host interfaces and installs a Windows Firewall rule limited to the local subnet and Tailscale's 100.64.0.0/10 address range. It does not configure router port forwarding. Do not expose TCP 8000 to the public internet.

## Connect Android on the same Wi-Fi

1. In JARVIS Settings, enter the PC LAN address shown by the script, for example http://192.168.1.20:8000.
2. Tap Save & test connection.
3. Enter the one-time code printed by Windows and tap Pair this phone.

## Connect Android from outside the home

Install and sign in to Tailscale on both the Windows PC and Android phone using the same private tailnet. Use the PC's Tailscale IPv4 address (100.x.y.z) with port 8000 in JARVIS Settings. The encrypted Tailscale overlay protects traffic between the devices. Keep the firewall rule enabled and do not configure public router port forwarding.

## Limitations

- This is a private single-host agent, not a public cloud relay.
- Windows must be powered on, signed in, and running the backend process.
- Camera/gesture control requires a supported camera and Windows vision dependencies.
- Android system-wide control remains limited by Android permissions and app sandboxing; Accessibility features require explicit user permission.
