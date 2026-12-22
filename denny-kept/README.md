# Kept for Umbrel

Write notes and checklists, attach files, and share a binder with other people on your server. You can import Google Keep notes and use Kept on the web, iOS and Android without a Kept Cloud subscription.

## First launch

1. Open Kept from your Umbrel home screen. The usual address is `https://umbrel.local:28393/`. Trust the Umbrel HTTPS certificate on the devices you use. Keep **Require Umbrel login** enabled, especially during initial setup.
2. Create the first Kept administrator account. Choose a separate password and save your recovery codes if you enable two-factor authentication. If you are moving an existing Kept server, use the restore procedure below **before** creating any accounts.
3. To migrate from Google Keep, select **Import from Google Keep** during setup and upload your Google Takeout ZIP. For large imports, allow room for both the archive and its contents.
4. To add other people, open **Users/Admin settings**. Public registration is off by default. Share individual notes or binders with view or edit access.

## Phones and web access

Choose your own server in the Kept mobile app. Use the same HTTPS address as in the browser, including port 28393, without an extra path. Sign in with your Kept credentials. The device must be able to reach the server and trust its certificate. If a client does not accept a local certificate, use a hostname and certificate the client trusts.

Umbrel protects the web interface, initial administrator creation, setup restore and server backup routes. The phone apps use Kept’s own API authentication. Anyone who can reach the app port can reach the Kept sign-in endpoint, even without an Umbrel account. Keep the service on a trusted network. If you add a reverse proxy, preserve the original host and HTTPS scheme and forward WebSocket upgrades for `/api/realtime`. Serve Kept at the root of its own hostname.

## Backup and restore

- **Full server backup.** Use the administrator panel to download a full ZIP. This includes all accounts, notes, images, attachments and web push keys. Store it privately on a separate device.
- **Scheduled backups.** Kept’s scheduled snapshots cover the SQLite database only. Set the time zone for the schedule in Umbrel’s app settings under `TZ`, for example `Europe/Berlin`. The default is UTC.
- **Restore to an empty server.** Before creating the first account, set `KEPT_ALLOW_RESTORE` to `1` in Umbrel’s settings for Kept. Save, reopen Kept and select **Restore from backup**. Upload the full server ZIP, then return the setting to `0`. Sign in with the restored account and check an attachment. Device-only phone backups must be restored in the mobile app.
- **Filesystem backup.** Stop Kept before copying or restoring the entire `data/kept/` directory. Preserve file ownership and include the database, uploads, attachments, session secret, keys and backup files.

## Package details

The [upstream image](https://github.com/ericerkz/kept/pkgs/container/kept) is pinned by digest for AMD64 and ARM64. The server runs as UID and GID 1000 with a read-only root filesystem and a dedicated Docker network. Only Umbrel’s app gateway serves the UI. The web service has no host port mapping. HTTPS supports browser features such as locked notes and web push.

[Kept](https://github.com/ericerkz/kept) © 2026 ericerkz is licensed under the [GNU AGPL v3](LICENSE.kept). See the [upstream notices](NOTICE.kept). The icon is a 256 px rendering of the [Kept web app icon](https://github.com/ericerkz/kept/blob/v1.9.12/src/assets/images/kept-icon-512.png). Gallery images show the running app with sample notes and Kept’s demo photos.

[Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Kept support](https://github.com/ericerkz/kept/issues)
