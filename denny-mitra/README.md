# Mitra on Umbrel

A calendar for your events, tasks and routines

Open Mitra from your Umbrel dashboard on HTTPS port `8847`. Trust Umbrel’s local certificate on the devices you use. Choose **Add your first integration → Mitra**, give the calendar a name and save. You can start adding events and tasks right away.

## Connected calendars

Use **Add Integration** in the sidebar for CalDAV, Apple Calendar, Todoist, Notion, Tempo or an iCalendar subscription. For Google Calendar, register a web OAuth client with Google’s CalDAV API enabled. Set `MITRA_URL`, `MITRA_GOOGLE_CLIENT_ID` and `MITRA_GOOGLE_CLIENT_SECRET` together in Umbrel’s app settings. The authorized redirect URI is your external HTTPS address followed by `/api/integrations/google/callback`. [Google Calendar setup](https://github.com/a11delavar/mitra/blob/v0.8.0/docs/integrations/google.md)

## Access and personal accounts

Umbrel sign-in protects the calendar and its API. Everyone granted access to the default workspace sees the same entries. To give each person their own calendars, configure `MITRA_URL`, `MITRA_OIDC_ISSUER` and `MITRA_OIDC_CLIENT_ID` before entering data. Add the client secret if your provider requires one. Register `/auth/callback` under the same external HTTPS address. Existing single-user calendars stay with the original workspace. [Mitra single sign-on](https://github.com/a11delavar/mitra/blob/v0.8.0/docs/sso.md)

For an external MCP client, first configure and verify Mitra’s OIDC sign-in. If the client needs direct access, you can then turn off the additional Umbrel sign-in and create a scoped Mitra token in **Settings → AI**. Keep Umbrel sign-in enabled whenever using single-user mode. [Mitra AI connectors](https://github.com/a11delavar/mitra/blob/v0.8.0/docs/ai-connectors.md)

## Backups

Mitra stores its SQLite database, connected accounts, attachments and reminder keys in `data/mitra` under the app’s storage location. For a manual backup, stop the app, copy this directory in full, and start it again. Keep your OAuth and OIDC settings with your backup. [Mitra backup guide](https://github.com/a11delavar/mitra/blob/v0.8.0/docs/backups.md)
