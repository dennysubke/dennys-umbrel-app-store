# SkySend on Umbrel

An encrypted way to share files and notes with expiring links

[SkySend 3.6.0](https://github.com/Skyfay/SkySend/releases/tag/v3.6.0) is available under **Files & Productivity** for AMD64 and ARM64.

## Send your first file

1. Open SkySend from the Umbrel dashboard. Use the HTTPS name shown by your Umbrel, usually `https://umbrel.local:18963`. Follow Umbrel’s instructions to trust its certificate on each device, including the recipient’s. Browser encryption requires a secure connection.
2. Keep **Require Umbrel login** enabled. SkySend needs no separate account. Drag in a file or folder, choose the expiration and number of downloads, then select **Encrypt and upload**. A new file link defaults to one download and one day.
3. Copy the full link, including the part after `#`. Send an optional password separately. A recipient who can reach the server uses the link without your Umbrel credentials. Anyone with the complete link and any required password can use it until it expires or reaches its limit.

To share a note, choose **Note**, add text or another block and choose **1** under the view limit for a single read. Select **Encrypt and share**. A recipient can always save a copy of what they see.

## Collect files

Open **Request**, describe what you need and choose the upload limits. Click **Create request**. Give the sender only the **Upload link**. Keep **Your inbox link** private. Open it while signed in to retrieve replies. The default request stays open for three days and accepts ten uploads. Each upload stays in the inbox for seven days unless deleted sooner.

## Access and storage

- The default address works on your local network. The package does not publish an internet endpoint. Both devices need to resolve the hostname and trust its certificate. For an existing HTTPS reverse proxy, set `BASE_URL` to its exact origin, including a nonstandard port if needed. Forward WebSockets and streaming uploads. Keep the Umbrel login in front of the management routes.
- Umbrel protects link creation, the inbox and the standalone upload API. Guest routes serve the web resources, public configuration and operations for existing share and request links. The link authorizes access to its contents. Turning off Umbrel login would also let visitors create new shares and requests. The upstream CLI does not handle Umbrel sign-in.
- In Umbrel app settings, `FILE_MAX_SIZE` limits a single upload (2GB). Several files travel together as one archive. `STORAGE_MAX_SIZE` covers encrypted files and request uploads (20GB). `NOTE_STORAGE_MAX_SIZE` covers notes in SQLite (1GB). These limits do not reserve disk space. Leave room for the database, backups and other apps.
- **My Links** lives in the current browser profile. Save the original links and inbox links securely before clearing site data or switching browsers. A server backup cannot recover a lost link key.

## Backup and recovery

Stop SkySend and back up the entire app data folder as one snapshot. Restore `data/state` (database and settings) and `data/uploads` (encrypted files) from that same snapshot while the app is stopped. Preserve ownership by UID and GID 1000. Keep the original HTTPS name for existing links. Restart SkySend and test with a saved, unexpired link. Never point the uploads directory at an existing collection. SkySend cleans up files that are missing from its database.

The packaged server runs on an internal network as UID 1000 with a read-only root filesystem. Only the Umbrel gateway serves the app. No separate database, S3 account or external identity provider is needed.

[Upstream source](https://github.com/Skyfay/SkySend/tree/v3.6.0) · [Configuration](https://docs.skysend.app/user-guide/configuration/environment-variables) · [License](LICENSE) · [Artwork](NOTICE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
