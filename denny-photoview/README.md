# Photoview on Umbrel

[Photoview 2.4.0](https://github.com/photoview/photoview/releases/tag/v2.4.0) turns the folders you already use into albums. Browse photos and videos by date, mark favorites and inspect camera settings. The package uses the official image for AMD64 and ARM64 and requires umbrelOS 2.0 or later.

## Connect your photos

1. In Umbrel Files, choose or create a folder for the collection. Put a few photos in a subfolder such as `Trip` to try it out.
2. In **Photoview's Umbrel app settings**, select that folder under **Photo library** and save. Wait for the app to restart. Photoview has no access to your library until you select a folder.
3. Open Photoview from Umbrel over HTTPS. On a default installation the LAN address is `https://umbrel.local:18960`. Keep **Require Umbrel login** enabled. Choose a username and a unique password for the first Photoview administrator. Enter **`/photos`** in **Photo path**, then select **Setup Photoview**. The first setup form can show the password as you type.
4. In Photoview, open **Settings → Scanner → Scan all users**. Open **Timeline** or **Albums** after the scan. Use **Periodic scanner** to pick up new files automatically. Keep the worker count at one on smaller servers.

Add and organize files in Umbrel Files. Each subfolder appears as an album. Photoview reads originals in place and cannot write to the selected folder. If setup cannot find `/photos`, check the folder grant and wait for the restart. For a removable drive or a network share, make sure it is mounted and readable before scanning.

## Optional features

- To group faces locally, set `PHOTOVIEW_DISABLE_FACE_RECOGNITION` to `false` in Umbrel before the first scan. It is off by default to limit processing and memory use.
- Video conversion and RAW processing can take time and disk space. Set `PHOTOVIEW_DISABLE_VIDEO_ENCODING` or `PHOTOVIEW_DISABLE_RAW_PROCESSING` to `true` to turn the corresponding processing off.
- **Places** needs geotagged photos and a public Mapbox token. The browser contacts Mapbox for the map. Only enter a URL-restricted public token in `MAPBOX_TOKEN`. Leave it blank to keep the map off.
- Sharing links still require access through Umbrel while its login protection is on. Keep your Umbrel password private. Review location information and original downloads before sharing.

## Storage and backups

The app runs as UID and GID 1000 on a private Docker network. Umbrel handles HTTPS and authentication. No extra database service, shared credentials or published container ports are needed.

| Location | Contents |
| --- | --- |
| `/photos` in Photoview | Read-only folder selected in Umbrel Files |
| `data/database/` | SQLite database with accounts, albums, settings and favorites |
| `data/media-cache/` | Thumbnails, previews and processed videos |

Allow room for previews and converted videos, especially on the first scan. Before a manual backup, let the scanner finish and stop the app. Save the whole app data directory and back up your original library separately. When restoring, reconnect the same folder with the same layout before scanning.

[Photoview documentation](https://photoview.github.io/en/docs/getting-started/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
