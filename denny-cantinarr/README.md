# Cantinarr on Umbrel

[Cantinarr](https://cantinarr.com) gives your household a place to request movies, TV seasons, ebooks, audiobooks and music. You can approve requests, follow downloads and link to playback on an existing media server.

## First sign-in

1. Open Cantinarr from Umbrel over HTTPS. On a device using the default hostname, the address is `https://umbrel.local:18500`. Follow Umbrel’s instructions for trusting its local certificate.
2. Enter `admin` and the app password shown under **Default credentials** in Umbrel. The installer creates this account before accepting connections. If you change the password in Cantinarr, use the new one on future visits. Umbrel continues to show the original password.
3. In **Settings → Add Instance**, select a service, enter its base URL and API key, test the connection and save. Choose a default library for movies or TV. For music and books, grant access to the relevant users.
4. Add an account for each member of your household under **Settings → Users**. Set their libraries, approval rules and request limits. For a first test, choose a title you have permission to access and check that it appears in the intended library manager.

## Other apps on the same Umbrel

Use these internal addresses for the standard Umbrel packages on the same Docker network. Copy the API key from the corresponding app. Enter the base URL without an API suffix. Inside Cantinarr, `localhost` points back to Cantinarr itself.

| Service | Base URL | Purpose |
| --- | --- | --- |
| Radarr | `http://radarr_server_1:7878` | Movie requests |
| Sonarr | `http://sonarr_server_1:8989` | TV and season requests |
| Lidarr | `http://lidarr_server_1:8686` | Album requests |
| Jellyfin | `http://jellyfin_server_1:8096` | Playback links and accounts |
| Audiobookshelf | `http://audiobookshelf_web_1:80` | Audiobook access |

Use a reachable address for Chaptarr or any other service on a separate host. You can browse the catalog before connecting a library. Each manager needs its own working sources, storage and download configuration to fulfill requests. Cantinarr mounts no media directories. Direct file downloads from Cantinarr are disabled.

The default **instant updates** callback is `http://denny-cantinarr:8585` on Umbrel’s Docker network. For services on other machines, set **CANTINARR_ARR_CALLBACK_URL** in Umbrel’s app settings to an HTTPS origin those machines can resolve and trust. Then configure instant updates again for each instance.

## Phones and privacy

Open the [mobile app](https://docs.cantinarr.com/use/apps/) and enter the same reachable HTTPS address as in the browser. Each device must trust the certificate. For remote invitations, configure **Settings → External Address** in Cantinarr with a trusted HTTPS URL that the recipient can reach. Share a single-use connect link for that person. Keep the administrator password private.

Cantinarr authenticates the web app, mobile clients and API itself. Its setup service runs without network access, creates the administrator through the local setup API and signs out. Subsequent starts preserve existing accounts. The running web service receives no initial password.

Discovery uses external catalogs such as TMDB. The web client can fetch fonts, rendering components and artwork from external hosts. Phone push is off by default. To opt in, set **CANTINARR_PUSH_GATEWAY_URL** to `https://push.cantinarr.com` in Umbrel’s app settings and allow notifications in Cantinarr. The server registers with the relay automatically. You can leave AI providers unconfigured.

## Backups and updates

Keep the entire `data/config` folder, mounted at `/config`. It includes the SQLite database, encryption key, settings and accounts. Stop the app before a manual copy. Restore the whole folder together with file ownership (UID and GID 1000). A missing key prevents recovery of saved service credentials. Back up connected services and media separately.

Umbrel manages updates. Both services use the [official 1.4.0 image](https://github.com/windoze95/cantinarr/releases/tag/v1.4.0) pinned to the same multi-platform digest for Linux AMD64 and ARM64. The upstream release promotes the tested candidate image, so its internal build string may include an RC suffix.

[Setup guide](https://docs.cantinarr.com/start/quickstart/) · [Backup guide](https://docs.cantinarr.com/install/backups/) · [Source and AGPL-3.0 license](https://github.com/windoze95/cantinarr/tree/v1.4.0) · [Umbrel packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
