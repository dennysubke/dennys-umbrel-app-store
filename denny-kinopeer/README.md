# Kinopeer on Umbrel

[Kinopeer 1.5.0](https://github.com/kinopeer/kinopeer/releases/tag/v1.5.0) brings movie and TV searches, release selection and the qBittorrent queue into one interface. This independent Community Store package uses the upstream image for AMD64 and ARM64.

## First use

1. Install **qBittorrent** and **Prowlarr** from the official Umbrel App Store. Prowlarr currently requires Transmission as well. Kinopeer sends downloads to qBittorrent.
2. Open Prowlarr, complete its setup and add the indexers you want to search. Kinopeer includes no indexers, media or video player.
3. Open Kinopeer from Umbrel over HTTPS on port 28398. Trust the Umbrel certificate on your device. Leave **Require Umbrel login** enabled. Everyone who can open the app can change settings and remove downloads, including their files.
4. Kinopeer tries the official qBittorrent app’s initial login. If prompted, use your current qBittorrent credentials. A login saved in Kinopeer takes priority on subsequent starts.
5. In **Search**, open a title and select **Find releases**. Compare the results, select the files and check available space. Use **Downloads** to monitor or pause the transfer. Only download material you have the right to use.

## Connections and privacy

The container runs as UID and GID 1000 on its own Docker network. Umbrel protects the entire interface, including the API. Kinopeer uses the official apps’ API routes on ports 8094 and 9696 through the Docker host gateway. It has no published container ports or direct access to downloads, the Docker socket or either application’s data directory.

At startup the package reads only the API key from Prowlarr’s configuration, including when its data is on an external drive. Restart Kinopeer after rotating that key. If automatic setup is unavailable, copy the key from **Prowlarr → Settings → General** to **Kinopeer → Settings → Connections → Prowlarr**. A key saved manually takes precedence.

Title searches use Kinopeer’s TMDB proxy by default. To send them directly to TMDB, enter your own TMDB API key in Settings. Artwork comes from TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB. Error reports and usage statistics are disabled by default and can be enabled separately in Umbrel’s app settings. See [Kinopeer’s privacy policy](https://github.com/kinopeer/kinopeer/blob/v1.5.0/PRIVACY.md) for details on optional notifications and telemetry.

## Storage and backup

Kinopeer keeps its settings, saved credentials, title matches and push subscriptions in `data/kinopeer`. Stop the app before a manual backup and keep that directory private. Restore it with UID and GID 1000. Back up your downloads and both companion apps separately. Keep the download path in qBittorrent under `/downloads`.

## Credits

[Kinopeer and its icon](https://github.com/kinopeer/kinopeer/tree/77999515e66e3bc5bbb159c88fd0f48e36bc9a37) © 2026 Alfred Shakhov and contributors, distributed under [GPL-3.0-or-later](LICENSE). The store icon uses the upstream filmstrip on a square background. The gallery uses [Kinopeer’s desktop screenshots](https://github.com/kinopeer/kinopeer/tree/v1.5.0/docs/screenshots). The posters and descriptions belong to their respective owners.
