# Floppy on Umbrel

A media diary for movies, TV shows, books, games and music

## Get started

1. Open Floppy from your Umbrel dashboard. Trust the Umbrel certificate on your device and use the local HTTPS address shown by Umbrel, usually `https://umbrel.local:18276`. The first run prepares the database and may take a few minutes.
2. Keep **Require Umbrel login** enabled. Click **Create your account**, save your Floppy password in a password manager and choose which kinds of media to track. You can skip the provider setup and return to it later.
3. When all accounts are ready, open the app settings in Umbrel and set `REGISTRATION` to `False`. This stops new signups and keeps existing accounts. Floppy has no shared demo account.
4. Search for a title, mark your progress or add it to a list. For an existing library, open **Settings → Providers**. To move from Yamtrack, import its CSV export. The two apps have separate data directories.

For instance-wide user management, the owner can grant an existing account administrator access. Replace USERNAME with your own Floppy username in the Umbrel terminal.

```sh
sudo docker exec denny-floppy_web_1 python manage.py promote_superuser USERNAME
```

## Providers and privacy

Metadata and artwork requests go to external services. Some providers require a personal API key. Configure them in Floppy or supply your own TMDB key in the Umbrel app settings. The app tracks your library and does not include streaming subscriptions or media files.

To log playback from Plex, Jellyfin or Emby, copy the private webhook address from the provider settings into the sending server. The server must resolve your Umbrel hostname and trust its HTTPS certificate. Only the three playback routes accept requests without an Umbrel login. Floppy checks the token in each URL. Treat these links like passwords.

The dashboard, registration, API and shared lists remain behind Umbrel login. External clients that cannot sign in to Umbrel will not be able to use these routes. The package does not publish a public server or enable host-network discovery.

## Storage and recovery

The package includes SQLite and a private Redis service. It runs on AMD64 and ARM64 without another Umbrel app. The web service and Redis run as UID 1000 with read-only root filesystems. Only the Umbrel proxy exposes a port. A small WSGI adapter preserves HTTPS links and keeps Floppy's login cookie separate from those of other Django apps.

| Directory | Contents |
| --- | --- |
| `data/db` | Library, accounts, provider settings and logs |
| `data/backups` | Local SQLite snapshots and scheduled CSV exports |
| `data/redis` | Persistent cache and background jobs |

Use Umbrel backups and keep a separate encrypted copy off the device. For a manual backup, stop Floppy before copying the whole data directory. Retain the original Umbrel recovery information. Floppy uses the installation's app seed to protect saved credentials. A CSV export covers only part of your data.

Restore the data with Floppy stopped and the original permissions intact. After restoring an older database, keep clients disconnected until startup migrations finish. Invalidate old sync contexts before reconnecting clients.

```sh
sudo docker exec denny-floppy_web_1 python manage.py invalidate_sync_contexts --all-users
```

[Source](https://github.com/dannyvfilms/Floppy) · [Deployment and backup guide](https://github.com/dannyvfilms/Floppy/blob/v26.12.10/docs/deployment.md) · [Release notes](https://github.com/dannyvfilms/Floppy/releases/tag/v26.12.10) · [License](https://github.com/dannyvfilms/Floppy/blob/v26.12.10/LICENSE)
