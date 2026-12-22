# SuggestArr on Umbrel

[SuggestArr](https://giuseppe99barchetta.github.io/SuggestArr/) finds movies and shows similar to what you watch. You can review each suggestion, send requests on a schedule or search for a title by describing what you want to watch.

## First launch

1. Open SuggestArr from Umbrel over HTTPS on port **28409**. Trust your Umbrel certificate on this device. Leave **Require Umbrel login** on, especially during setup. The first person to open SuggestArr can create its administrator account.
2. Choose a username and a unique password. Select **Start Setup**, connect Plex, Jellyfin or Emby and choose whose history and which libraries to include.
3. Enter your [TMDB API key](https://www.themoviedb.org/settings/api) and test the connection.
4. Choose **Seer** in the wizard to send requests through [Seerr](https://github.com/seerr-team/seerr). For direct requests, connect Radarr v5 or later for movies, Sonarr v4 or later for series, or both. Use the API keys from those services. They can run on separate machines.
5. Choose a schedule. Keep the default SQLite database for a standalone installation. Under **Approvals**, turn on **Require approval before delivery** to review suggestions before they reach your request service. Check the delivery setting on each job, since it can override the default.

## Connecting your services

Enter a base URL reachable from SuggestArr. For example, if your Umbrel is at `192.168.1.50`, try `http://192.168.1.50:8096` for Jellyfin and `http://192.168.1.50:5056` for Seerr on a trusted LAN. Replace the sample IP with your server’s address. Use HTTPS with a trusted certificate across networks. Inside the container, `localhost` points back to SuggestArr and Docker names from other apps are outside its private network.

| Official Umbrel package | Default LAN port |
| --- | --- |
| [Jellyfin](https://github.com/getumbrel/umbrel-apps/tree/master/jellyfin) | 8096 |
| [Plex](https://github.com/getumbrel/umbrel-apps/tree/master/plex) | 32400 |
| [Emby](https://github.com/getumbrel/umbrel-apps/tree/master/emby) | 8103 |
| [Seerr](https://github.com/getumbrel/umbrel-apps/tree/master/jellyseerr) | 5056 |
| [Radarr](https://github.com/getumbrel/umbrel-apps/tree/master/radarr) | 7878 |
| [Sonarr](https://github.com/getumbrel/umbrel-apps/tree/master/sonarr) | 8989 |

Use the connection tests before saving. An API behind a separate browser sign-in page cannot accept direct requests. If your server redirects to a login page, use an API endpoint that accepts the service’s own credentials. Seerr can handle both movies and series if the individual services are only accessible to Seerr.

## Jobs and privacy

Set **TZ** in the Umbrel app settings for local schedules, for example `Europe/Berlin`. The default is UTC. Preview a job before running it and start with a small limit. In **Requests**, check what is waiting for approval and what has already been sent. Leave cleanup off unless you want SuggestArr to remove old requests and potentially delete media through the connected services. Review a dry run first.

SuggestArr contacts TMDB for metadata. AI Search is optional and needs an OpenAI-compatible provider. Depending on your settings, the provider can receive prompts and watched titles. The browser also loads fonts and icons from external sites. The Umbrel login covers the entire installation, including API routes and links you share.

## Storage and backup

The [upstream image](https://hub.docker.com/r/ciuse99/suggestarr/tags?name=v3.8.0) is pinned for AMD64 and ARM64. It runs under UID and GID 1000 with a read-only root filesystem. Only the Umbrel proxy exposes the web interface. SuggestArr needs no media folder mount or Docker socket.

The `data/config` folder maps to `/app/config/config_files`. It includes the SQLite database, settings, service credentials and the generated session key. Stop the app before a manual backup and restore the whole directory together. Keep backups private. If you configure an external database, back it up separately.

[Release notes](https://github.com/giuseppe99barchetta/SuggestArr/releases/tag/v3.8.0) · [Installation guide](https://github.com/giuseppe99barchetta/SuggestArr/blob/v3.8.0/docs/INSTALLATION.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-suggestarr) uses the [project icon](https://github.com/giuseppe99barchetta/SuggestArr/blob/v3.8.0/unraid/logo.png) and [upstream screenshots](https://github.com/giuseppe99barchetta/SuggestArr/tree/455743bc191cbbbe70fbb43c017e9ed6cb3c1efd/docs/assets/screenshots). SuggestArr is distributed under the [MIT license](LICENSE). Posters and ratings in the screenshots come from [TMDB](https://www.themoviedb.org/). This product uses the TMDB API but is not endorsed or certified by TMDB.
