# Filestash on Umbrel

Filestash opens local and remote storage in a browser. Use it to move files, preview photos and PDFs, edit text, or download a folder as a ZIP.

## First connection

1. Open Filestash from the Umbrel dashboard over HTTPS. Trust your Umbrel's local certificate on the device if prompted.
2. Select **Umbrel** and click **Connect**. Enter the Filestash password shown under **Default credentials** in Umbrel. There is no username.
3. Drop a file into the browser. The same file appears in **Files → Downloads → Filestash**.

To use another folder, open the app's settings in Umbrel and change **Folder access → Filestash folder**. The selected folder appears as `/files` inside the container. This changes which folder opens. Existing files stay in the original location. Choose a writable folder and remember that renames and deletions apply to the originals. Review active sessions and revoke existing shares before switching folders, as links can refer to paths in the replacement folder.

## Remote storage and administration

Select **SFTP**, **SMB**, **WebDAV** or **S3** and use the credentials for that service. The server must be reachable from your Umbrel. Use the server's LAN address or DNS name. Inside Filestash, localhost refers to its own container. Connections open individually, without importing your remote library.

To configure additional storage types or change the administrator password, open `/admin/` on the same origin as Filestash. The Umbrel connection uses that same administrator password. Keep it private. After a password change, use the new password for both. Umbrel continues to display the original default.

Keep **Require Umbrel login** enabled. This also protects shared links, so recipients need access through Umbrel. Do not send anyone your Umbrel or Filestash password. The default share permission is viewer. The optional Collabora Office server is not bundled. Text editing and PDF and photo previews work without it.

## Storage and recovery

- Back up the app's `data/state` directory with Filestash stopped. It includes the configuration, local database, tags and share records. Keep the corresponding Umbrel recovery information safe. The configuration secret is derived from this Umbrel installation.
- Back up the selected folder and remote services separately. Changing the folder or moving the app's data drive does not copy their contents.
- Restore the complete state before starting the app. Setup preserves an existing configuration and stops on an empty configuration file. Restore a good backup instead of deleting the configuration, which can invalidate sessions and links.
- If a remote login fails, verify access from the Umbrel network. For local permission errors, check whether the selected folder is writable in Umbrel Files.

## Package details

This package targets umbrelOS 2.0 or later on Linux AMD64 and ARM64. The Umbrel proxy serves port 18525. Filestash listens on port 8334 on a separate Docker network. A network-disabled setup container uses only the htpasswd tool to hash Umbrel's generated password on first install. Both services run as UID and GID 1000 with all Linux capabilities dropped.

The digest in Compose pins the [upstream image](https://hub.docker.com/r/machines/filestash) to build 0.6.20261220 from [3876470](https://github.com/mickael-kerjean/filestash/tree/387647097bc008b63895d07e768515e99569bd6b). Check both architectures and the version reported by `/about` when updating.

[Filestash documentation](https://www.filestash.app/docs/) · [Package issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
