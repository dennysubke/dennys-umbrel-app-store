# Trailarr on Umbrel

A trailer downloader for movies and TV shows

[Trailarr](https://github.com/nandyalu/trailarr) checks your library for missing trailers and can save them next to the original videos. Plex, Jellyfin and Emby can then show local trailers. To import a library, connect at least one Radarr, Sonarr or Plex server. It can run on another computer.

## First launch

1. Trust the Umbrel HTTPS certificate on your device. Open Trailarr from Umbrel on port **7889**. Keep **Require Umbrel login** enabled. Sign in as **admin** with the password in the app’s Umbrel credentials. You can change it under **Settings → About → Update Login**. Umbrel continues to show the initial password.
2. Check the movie and TV folders in **Umbrel app settings → Folder access**. Select the same folders your media server uses. Use a copy of a small library for the first run. Trailarr has write access and can replace or delete files.
3. In the setup guide, choose **Continue → Add a connection**. For Radarr or Sonarr, enter a reachable server URL and the API key from **Settings → General**. Click **Test** and check every path. For Plex, sign in with Plex and select your server.
4. Adding a [TMDB API key](https://nandyalu.github.io/trailarr/user-guide/settings/tmdb/) is optional. It lets profiles prefer official trailers in a chosen language and find trailers for individual seasons. Standard trailer searches can use YouTube without a TMDB key.
5. Review the list of missing trailers. Choose **Leave them off for now** to stay in preview mode. Check **Settings → Profiles** for file names, formats, filters and resolution. Try a manual download for one title and check the resulting file before enabling automatic downloads under **Settings → General**.

## Library paths

The default folders match the official Umbrel [Radarr](https://github.com/getumbrel/umbrel-apps/tree/master/radarr) and [Sonarr](https://github.com/getumbrel/umbrel-apps/tree/master/sonarr) packages. Replace the sample LAN address with your server’s address. Use HTTPS with a trusted certificate across networks.

| Source | Example server on a trusted LAN | Folder in Umbrel Files | Path To in Trailarr |
| --- | --- | --- | --- |
| Radarr | `http://192.168.1.50:7878` | Downloads/movies | `/downloads/movies` |
| Sonarr | `http://192.168.1.50:8989` | Downloads/shows | `/downloads/shows` |

The paths are case-sensitive. If Radarr reports `/movies`, leave **Path From** at `/movies` and set **Path To** to `/downloads/movies`. When you select another source in Umbrel, the path inside Trailarr stays the same. Pause automatic jobs before switching folders. Check the mappings again before resuming.

Inside the container, `localhost` refers to Trailarr. For the official Plex package the usual LAN port is **32400**. When Plex is your only source, make sure Trailarr can reach the same media directories for writing. The app has its own Docker network. Only Umbrel’s proxy serves the web UI and API. No API routes bypass Umbrel sign-in.

## Storage and updates

- **App data** lives in `data/config`, mounted at `/config`. It includes the SQLite databases, `.env`, credentials and profiles. Stop the app before a manual backup and keep that directory private. Back up the media folders separately. Logs and cached posters are excluded from Umbrel app backups.
- **File access** uses UID and GID 1000. The package creates the two default media folders if missing. It leaves existing folder permissions alone and does not mount the rest of Downloads. On network shares, confirm that this user can create files and that the share is available before a scan.
- **Downloads** start in preview mode. Automatic deletion of corrupted trailers is initially off. Manual actions and cleanup rules can still change files. Download only material you have permission to save. Searches can send titles and metadata to external services.
- **Time and updates** are in Umbrel app settings. Set `TZ` to a zone such as `Europe/Berlin`. The pinned image includes yt-dlp. Set `UPDATE_YTDLP` to `true` if you want Trailarr to download a newer stable version at startup. The container setting takes precedence over the switch in Trailarr.
- **Video processing** uses FFmpeg. Umbrel can expose supported GPUs for hardware acceleration. Availability depends on your hardware, drivers and selected codec. The upstream image supports both AMD64 and ARM64.

[Setup guide](https://nandyalu.github.io/trailarr/getting-started/03-setup/) · [Release notes](https://github.com/nandyalu/trailarr/releases/tag/v0.15.1) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Gallery credits](NOTICE) · [GPL v3](LICENSE)
