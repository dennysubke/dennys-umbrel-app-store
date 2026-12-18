# filex on Umbrel

Browse files on your Umbrel and connected storage in one window. The [full filex image](https://github.com/BRF-Tech/filex/blob/v0.70.1/docs/DOCKER.md) includes tools for photo, video and PDF previews. It runs on AMD64 and ARM64 without a separate database server.

## First sign-in

1. Install **filex** from Denny’s Community Store and open it from your dashboard. The default local address is `https://umbrel.local:18493/drive/`. Use the hostname shown by your Umbrel and trust its local certificate on the devices you use.
2. Sign in as `admin@local` with the app password under **Default credentials** in Umbrel. This account is created on first start. If you change the password in filex, use the new one on subsequent visits.
3. Select **Files** in the sidebar and upload a document. Only the app’s private folder is connected on a fresh install.
4. To add users, manage access or connect remote storage, open the **Admin** panel at `/admin/` on the same host and port. Use **Storages** to add S3, SFTP, WebDAV, FTP or SMB storage.

## Connect an existing folder

In Umbrel’s settings for filex, select one **Umbrel folder**. This gives filex read, write and delete access to that folder and its contents. Choose only the directory you want to manage. Save and wait for the app to restart.

Open **Admin → Storages → Add storage** in filex. Choose local storage, name it **Umbrel** and enter `/srv/umbrel` as its filesystem path. Save and check its access rules before granting other users access. **Files** remains a separate storage. Review shares and remove the extra storage in filex before switching the selected folder to a different directory.

## Share files

Right-click a file, choose **Share**, set the link options and enable link sharing. Send the PIN separately. **My shares** lets you revoke the link. To collect files from someone else, use an upload link.

filex authenticates users and clients itself. The additional Umbrel login is off so recipients can use a link without an Umbrel account. Keep the service on a trusted network. Links point to the local HTTPS address by default. If you already have a reachable HTTPS domain, set `FILEX_PUBLIC_URL` in the app settings to its origin, including a nonstandard port if needed. This setting alone does not provide remote access. Allow WebSockets and large uploads on any additional reverse proxy.

For [WebDAV and S3 clients](https://github.com/BRF-Tech/filex/blob/v0.70.1/docs/PROTOCOLS.md), open **Connections** in the sidebar and create a separate credential for each client. The package publishes no extra host ports. Office editing is optional and requires a separate app inside filex. No antivirus engine is bundled.

## Data and backups

| App data directory | Contents |
| --- | --- |
| `data/filex` | SQLite database, accounts, settings, access rules, shares, indexes and previews |
| `data/files` | Original uploads in the private Files storage |

Stop filex before a manual backup. Keep both directories together with their ownership and permissions. Preserve your Umbrel recovery information. The key that protects stored secrets is derived from the Umbrel app seed. Restoring to a different seed can leave saved credentials unreadable. Back up connected folders and remote storage separately. Umbrel can skip the regenerable thumbnail and file caches.

The server runs as UID and GID 1000 on a dedicated Docker network. Updates come through the community store. The web service uses port 5212 internally and Umbrel serves HTTPS on port 18493.

[Upstream project](https://github.com/BRF-Tech/filex) · [Documentation](https://docs.filex.sh) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
