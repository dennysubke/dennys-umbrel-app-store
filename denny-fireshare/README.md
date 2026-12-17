# Fireshare on Umbrel

Upload a recording, trim it in your browser and share the watch link. You can group clips by game, make playlists and keep photos in the same library.

## First sign-in

1. Open Fireshare from Umbrel over HTTPS. Trust your Umbrel’s local certificate authority on the devices you use.
2. Enter `admin` and the app password shown by Umbrel. You can change this password in Fireshare. Umbrel continues to display the original password.
3. Upload a short MP4 or a photo. To include existing files, open Fireshare’s settings **in Umbrel** and choose one or both optional folders. Allow a few minutes for the next scan.

## Who can see a link?

Fireshare handles authentication so people with a link can watch without your Umbrel credentials. Guests cannot browse the library, upload files, select folders or assign games. Keep the service on a trusted network and share only material you intend others to see.

- **Videos** start unlisted. Anyone who can reach the server and knows a watch link can play its video. Add a password in the video editor before sending the link to restrict playback for guests. Signed-in Fireshare accounts do not need that password.
- **Photos** start private. Make a photo public before sharing it with a guest.
- **Collections** have their own access settings. Check the contents and permissions before sharing a collection.

A local address such as `https://umbrel.local:18490` only works for recipients who can reach it and trust its certificate. No tunnel, DNS record or port forwarding is set up during installation. For an existing HTTPS reverse proxy, set `DOMAIN` in Umbrel to its hostname without a scheme or path for previews and notifications. Open Fireshare at that address when copying links, or set the full HTTPS share link domain in Fireshare’s General settings.

## Storage

| Location in the app | Purpose |
| --- | --- |
| `/data` | Accounts, SQLite database, settings and the generated session key |
| `/processed` | Previews, edits, links and transcoded copies |
| `/videos` and `/images` | Writable storage for uploads |
| `/videos/Library` and `/images/Library` | Optional read-only folders selected in Umbrel |

Leave the upload folder set to `uploads`. Select only media you want indexed. External files stay in place and must be backed up separately. Keep the entire app data directory together when backing up or moving the app. Uninstalling the app can remove your uploaded originals.

The pinned [Fireshare Lite image](https://hub.docker.com/r/shaneisrael/fireshare) runs on AMD64 and ARM64. It uses FFmpeg on the CPU. Automatic conversion starts off to conserve disk space and CPU time. You can enable it in Fireshare. The optional `STORAGE_LIMIT_GB` setting in Umbrel counts indexed media and generated files when accepting uploads. A value of `0` leaves the limit off.

[Fireshare 1.10.1](https://github.com/fireshare-app/fireshare/releases/tag/v1.10.1) · [Upstream documentation](https://github.com/fireshare-app/fireshare/tree/v1.10.1/docs) · [GPL-3.0](https://github.com/fireshare-app/fireshare/blob/v1.10.1/LICENSE) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
