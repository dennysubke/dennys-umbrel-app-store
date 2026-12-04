# Fileship on Umbrel

A file and screenshot sharing service for your own cloud

Open Fileship from the Umbrel dashboard and sign in as `admin` with the initial password shown by Umbrel. To choose another password, open **Settings → Security**. The initial password is unique to this installation. Restarts and updates preserve your current login.

## Uploads and sharing

Drag a file onto the dashboard to upload it. To connect ShareX, open **Settings → Integrations** and download the configuration for your instance. A link created at your local Umbrel address works on your LAN. For remote sharing, route your HTTPS domain to the app with support for WebSockets and streaming uploads. Open that domain when uploading, then set **Administration → Instance → General → Dashboard address** to the same URL for email and single sign-on. Each recipient must be able to reach the address in the link.

## Storage and updates

Fileship uses the app's Umbrel storage location. Its `data/fileship` directory holds uploads, thumbnails, backups and the encryption key. PostgreSQL lives under `data/postgres`. Back up both together while the app is stopped. Keep `fileship/secret.key` with the matching database.

Install updates through the Umbrel store. The package uses the upstream Fileship and PostgreSQL images. The upstream Docker-socket updater is omitted. AI analysis and anonymous telemetry are initially disabled. To use local OCR, captions and semantic search, enable AI under **Administration → Instance → AI**. The Low preset needs at least 4 GB of RAM and downloads models on first use.

[Fileship documentation](https://github.com/hanzydev/Fileship/tree/v6.8.1/docs)
