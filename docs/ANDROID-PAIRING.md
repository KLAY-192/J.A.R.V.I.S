# Connect the Android app to the Windows JARVIS host

1. Start JARVIS on Windows. The desktop app creates and stores a private device token in its Electron user-data directory. Open Settings in JARVIS and copy the pairing token.
2. Put the phone and Windows PC on the same trusted Wi-Fi network.
3. On Windows, run `ipconfig` and find the IPv4 address of the Wi-Fi adapter (for example, `192.168.1.25`).
4. On Android, open Settings in JARVIS. Set the server URL to `http://WINDOWS-IP:8000`, paste the pairing token, and tap Save settings.
5. If Windows Firewall asks, allow JARVIS/Python on **Private networks only**. Do not create a public-network rule.
6. Keep the Windows JARVIS app running while using the phone client.

## Remote access outside the home

Do not port-forward TCP 8000 to the public internet. For remote use, connect both devices through a private encrypted VPN such as a personally managed WireGuard or Tailscale network, then use the Windows PC's VPN address. The pairing token is a secret; do not send it in public chats.

## Troubleshooting

- Confirm Windows is listening on TCP 8000 and both devices are on the same LAN/VPN.
- Check that the server URL uses the Windows PC's IPv4/VPN address, not `127.0.0.1`.
- A 401 response means the pairing token is missing or incorrect. Copy it again from the Windows app.
- The public `/health` endpoint is only a connectivity check; all device APIs and telemetry require the pairing token.
