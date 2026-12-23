# Movary on Umbrel

A movie diary for ratings, watchlists and viewing history

## Set up your diary

1. Get your **API Key (v3)** from [The Movie Database](https://www.themoviedb.org/settings/api). Movary needs the short API key for searches and metadata. The longer API Read Access Token serves a different purpose.
2. Trust your Umbrel HTTPS certificate and open [Movary](https://umbrel.local:28432/) using your device's local hostname. Keep **Require Umbrel login** enabled. The first person to finish setup becomes the Movary administrator.
3. Enter an email address, an alphanumeric username and a password of at least 15 characters. The administrator signs in automatically. There is no shared default password.
4. Go to **Settings → Server → General**, paste the key into **TMDB API Key**, select your time zone and click **Submit**. Choose **Add movie** to search for a title, then log a play or save it to your watchlist.

Each viewer can have their own account. Add people under **Settings → Server → Users** and review each account's privacy settings before sharing the installation. Public registration is disabled. Configure outgoing email before relying on password resets.

## Bring in an existing history

Movary supports imports from [Letterboxd](https://docs.movary.org/features/letterboxd/), [Trakt](https://docs.movary.org/features/trakt/) and [Netflix](https://docs.movary.org/features/netflix/). For Letterboxd, import diary.csv before ratings.csv. Export your current data under **Settings → Account → Personal data** before a large import. Try a short list first and check the dates and ratings. Movie searches and metadata requests contact TMDB. Movary caches poster images locally.

## Log plays from a media server

In **Settings → Integrations**, choose Plex, Jellyfin, Emby or Kodi. Generate a personal webhook URL and follow the instructions for that player. The sender must resolve your Umbrel hostname and trust its HTTPS certificate. If you rename your Umbrel, restart Movary and update the URL in the sender.

Only the four player-specific paths under `/webhooks/` accept events without an Umbrel browser session. Movary checks the personal token in each URL. Keep the whole URL private and regenerate it if shared accidentally. The dashboard, settings and REST API still require Umbrel authentication. The app does not have access to your media folders.

## Storage and recovery

The upstream container runs database migrations and the job worker. SQLite, account settings, watch history, reviews and the image cache are stored under `data/storage`. Only `data/storage/app/public` is mounted into the web root. The database and logs are outside it.

Stop Movary before a manual backup. Save the entire `data/storage` directory and protect your Umbrel recovery information. The application secret depends on your Umbrel seed and the app ID. Restore both the original data and the same secret on the matching app version. A CSV export covers personal lists only. Movary is still pre-1.0, so take a backup before updating.

[Movary 0.84.2](https://github.com/leepeuker/movary/releases/tag/0.84.2) · [Documentation](https://docs.movary.org/) · [Backup guide](https://docs.movary.org/backup-and-restore/) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits](NOTICE)
