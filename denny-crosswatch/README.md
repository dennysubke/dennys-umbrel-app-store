# CrossWatch on Umbrel

[CrossWatch](https://www.crosswatch.app/) keeps your watchlists, viewing history, ratings and playback positions in sync. You can connect media servers to each other, connect a server to a tracker or keep a local copy with CW Tracker. Check the [support matrix](https://wiki.crosswatch.app/getting-started/support-matrix) for the features available on both sides of a pair.

## First launch

1. Open CrossWatch from your Umbrel dashboard over HTTPS on port **28411**. Trust the Umbrel certificate on your device and leave **Require Umbrel login** on. The first person through this gate can create the CrossWatch administrator.
2. Select **Set up sign-in**, choose a username and a unique password, then select **Enable sign-in**. This creates a separate local account. Keep the web server inside CrossWatch on HTTP port 8787. Umbrel handles HTTPS.
3. In **Settings → Connections**, add a server or tracker and test the connection. For better title matching, add a TMDb metadata key. Only connect accounts you want to share viewing data with.
4. Under **Settings → Synchronization → Sync pairs**, select a source and destination. For a first run, try a one-way copy of watch history from your media server to CW Tracker. Leave removals off and review the proposed changes in **Interactive Sync**. Check the results before enabling two-way sync. A removal can propagate to another account.
5. For automatic updates, set **TZ** in the Umbrel app settings, for example `Europe/Berlin`, and create a schedule in CrossWatch. The default time zone is UTC.

## Connecting media servers

Use a URL the container can reach. Replace the sample address with the LAN address of the device running the service. These examples use the default ports of the corresponding official Umbrel apps on a trusted network.

| Server | Example base URL |
| --- | --- |
| [Plex](https://github.com/getumbrel/umbrel-apps/tree/master/plex) | `http://192.168.1.50:32400` |
| [Jellyfin](https://github.com/getumbrel/umbrel-apps/tree/master/jellyfin) | `http://192.168.1.50:8096` |
| [Emby](https://github.com/getumbrel/umbrel-apps/tree/master/emby) | `http://192.168.1.50:8103` |

Inside CrossWatch, `localhost` points to CrossWatch itself. Other apps’ Docker names are outside its private network. The server must accept API requests with its own credentials. Use trusted HTTPS for remote connections. For a provider that needs a browser redirect, register the exact callback URL shown by CrossWatch and complete sign-in in the same browser.

## Playback events and privacy

**Watcher** monitors playback through the connected server. Start here if the server cannot reach your Umbrel or does not trust its certificate. Pick one source of playback events per account to avoid duplicates.

For webhooks, configure a destination in CrossWatch and copy the full generated URL into the sending server, including its secret. The host must resolve on that server. Only `/webhook/plex`, `/webhook/plexwatcher` (ratings), `/webhook/jellyfin` and `/webhook/emby` skip the Umbrel login. CrossWatch checks the webhook secrets. Keep these URLs private and regenerate them if shared accidentally.

The interface, API and remaining routes require an Umbrel session. Clients that cannot sign in to Umbrel, including the Kodi companion and external API clients, cannot use those routes with the default settings. Keep the installation on a trusted network or VPN. Do not expose it directly to the internet.

## Storage and recovery

The [upstream image](https://hub.docker.com/r/cenodude/crosswatch/tags?name=0.17.0) is pinned for AMD64 and ARM64. It runs as UID and GID 1000 with a read-only root filesystem and no access to media folders or the Docker socket. CrossWatch 0.17.0 uses more local database storage to reduce memory use. An SSD is recommended.

Umbrel stores the entire `/config` directory in `data/config`. This includes the database, settings, secret key, tracker data, snapshots and local backups. Stop the app before a manual copy. Include hidden files such as `.cw_master_key` and `.cw_databases`, keep the backup private and restore everything together. Download a separate backup before uninstalling. A local backup inside the app is removed with its data.

[First-time setup](https://wiki.crosswatch.app/getting-started/first-time-setup) · [Release notes](https://github.com/cenodude/CrossWatch/releases/tag/v0.17.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

CrossWatch is © 2025–2026 CrossWatch / Cenodude and distributed under the [GNU AGPL v3](LICENSE). The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-crosswatch) uses the [project icon](https://github.com/cenodude/CrossWatch/blob/v0.17.0/assets/pwa/icon-512.png) and [documentation screenshots](https://github.com/cenodude/CrossWatch/tree/v0.17.0/docs/images/screenshots) with a custom background, browser frame and captions. The sample titles and artwork belong to their respective owners.
