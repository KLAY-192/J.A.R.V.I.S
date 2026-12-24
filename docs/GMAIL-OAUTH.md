# Gmail read-only setup

JARVIS requests only the Google `gmail.readonly` scope. It can list recent message sender, subject, date, and snippet; it does not request permission to send, delete, or modify messages.

## Configure Google OAuth

1. In Google Cloud Console, create or select a project and enable the Gmail API.
2. Configure the OAuth consent screen and add your Google account as a test user if the app is in testing mode.
3. Create an OAuth client with application type **Desktop app**.
4. Copy the Client ID and Client Secret into JARVIS Windows Settings under the Gmail OAuth fields, then save settings.
5. In JARVIS on Windows, choose **Connect Gmail (read only)**. Complete Google's consent page in the browser that opens.
6. Return to JARVIS and use **Check Gmail**, or ask JARVIS to check your recent messages while using the Groq provider.

The local OAuth callback is `http://127.0.0.1:8000/api/gmail/callback`. Start authorization from the Windows app because the callback must return to the same Windows computer that runs the backend.

## Security

- JARVIS requests `https://www.googleapis.com/auth/gmail.readonly` only.
- Refresh tokens and OAuth client credentials are stored in the Windows Credential Manager through the existing credential-store adapter.
- The callback accepts requests only from loopback and validates a one-time OAuth state value.
- Do not paste OAuth secrets into public chats or commit them to Git.
- Disconnect/revoke access from your Google Account's third-party access page if you no longer want JARVIS to read mail.
