# Immich Memories on Umbrel

Make a short MP4 from photos and video clips already in Immich. [Immich Memories](https://github.com/sam-dumont/immich-memories/releases/tag/v1.1.0) is an independent companion app. It can use the official Immich app on the same Umbrel or a server elsewhere. It does not install a second photo library or mount your originals.

## Connect your library

1. Use a current Immich server (at least **2.7.5** on v2 or **3.2.4** on v3). In Immich, open **Account Settings → API Keys → New API Key**. Give the app a separate key with the ten permissions below.
2. Launch Immich Memories from Umbrel over local HTTPS, normally at `https://umbrel.local:22830`. Trust your Umbrel local certificate and sign in to Umbrel if prompted. For the app login use **admin** and the password shown under **Default credentials** in Umbrel.
3. In **Settings → Immich Connection**, enter the server address without `/api`. For the official app on this Umbrel, use **`http://immich_server_1:2283`**. For a different server, use its reachable address, preferably HTTPS with a trusted certificate. Inside the container, `localhost` points to Immich Memories itself.
4. Paste the key and click **Test Connection**. Check the account name and click **Save Config**. A blank key field after saving is normal. If you change servers, enter the new key in the same step. To use browser links to Immich, set `immich.public_url` under **Settings → Configuration** to the address you open in your browser.
5. On **Memory**, click **Download models** if shown. The first download requires internet access. Pick **Album**, choose 20–50 photos or short clips and try a length of **0.5 minutes**. Click **Cut**, review the shots, then **Render** and **Download film**. Keep uploads off for a read-only key.

Before the first connection is saved, the Memory page may report **Immich unreachable**. Finish the setup in Settings and reopen Memory. If an album is visible but the cut is empty, check whether your files still contain camera information. The app normally skips photos with no camera in their EXIF metadata. For an album of exported or shared pictures, open **Length and pictures → Accept forwarded and downloaded media** for that film.

### Read permissions

| Purpose | Permissions |
| --- | --- |
| Connect and select an album | `user.read`, `album.read` |
| Browse media and download source files | `asset.read`, `asset.statistics`, `asset.view`, `asset.download` |
| Use people and places | `face.read`, `person.read`, `person.statistics`, `map.search` |

Optional `tag.read` speeds up checks for previously generated films. Optional `stack.read` groups stacked pictures. No write or delete permission is needed to download a film. If you want finished films delivered to Immich, review the [separate upload permissions](https://sam-dumont.github.io/immich-memories/docs/run/docker#the-api-key) first. Everyone who can sign in to the app can work with the connected library.

## Music, trips and hardware

- Music is included. To supply your own, select a read-only **Soundtrack music** folder in Umbrel. Organize it into mood subfolders such as `calm`, `happy` and `tender`. The app sees it at `/home/immich/Music/Memories`.
- For trip detection, enter both home coordinates in Settings. Set the schedule time zone in Umbrel with `TZ`, for example `Europe/Berlin`. The default is UTC.
- The upstream Basic image supports AMD64 and ARM64. It runs on CPU and exports up to 1080p. Budget **two cores and 4 GiB of RAM** in addition to Immich. The container has a 4 GiB memory limit. A full year may take hours to process. No GPU device or external text model is required.
- Plan for about **25 GB** of app data plus **0.35 GB per 1,000 items** in your library, the container image and space for your films. If storage runs low, clear individual caches in Settings while idle. Keep the run history and saved edits.

## Backups and recovery

Umbrel stores the database, settings, models and working files in `data/state` and films in `data/output`. Backups exclude temporary processing files, thumbnail, video and prepared-source caches. The rest of the state includes your edits and can contain private media. Protect backups accordingly. Back up Immich and your optional soundtrack folder separately.

The app encrypts saved API keys with a dedicated key derived from Umbrel. Preserve the original Umbrel recovery information with your backups. Moving to a different seed requires entering your credentials again. Before uninstalling, save any films you want to keep and revoke the dedicated API key in Immich.

[First film guide](https://sam-dumont.github.io/immich-memories/docs/get-started/first-film) · [Storage and backups](https://github.com/sam-dumont/immich-memories/tree/v1.1.0/docs-site/docs/run/maintenance) · [Gallery and photo credits](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-immich-memories) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
