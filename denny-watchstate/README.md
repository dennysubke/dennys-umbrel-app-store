# WatchState on Umbrel

[WatchState 1.11.1](https://github.com/arabcoders/watchstate/releases/tag/v1.11.1) keeps your watch history and resume positions on Umbrel. Use one media server to make a local backup, or sync across Plex, Jellyfin and Emby. The servers can run on Umbrel or elsewhere on your network.

## First import

1. Open WatchState from Umbrel over HTTPS, normally at [umbrel.local:18496](https://umbrel.local:18496). Trust Umbrel’s local certificate on your device. Choose **Create account** and save a unique password. Usernames accept lowercase letters, digits and underscores.
2. In **Backends → Add Backend**, connect the server whose history you trust most. Use a server address that the WatchState container can reach. For example, if Jellyfin listens on port 8096 at 192.168.1.20 on your trusted LAN, use `http://192.168.1.20:8096`. Inside WatchState, `localhost` points to WatchState itself. Prefer HTTPS wherever the server supports it.
3. Select the right user. Enable **Import**, turn off **Export**, and enable the one-time import and backup. Check **Activity → Logs → Task** for completion. Open **History → Records** and check a few movies, episodes and resume positions. Find the snapshot in **Settings → Backups**.
4. Back up the second server before allowing writes. For a one-way copy, enable only **Export** on the destination. Leave the source on import only. For two-way sync, follow the linked guide and verify title matches on both servers before enabling exports. Give each viewer a separate WatchState identity.

## Keep the libraries in sync

Under **Activity → Tasks**, enable Import and Export once you have chosen the direction. Start with a few imports per day for large libraries. Adjust **TZ** in Umbrel’s WatchState settings for local schedules, for example `Europe/Berlin`.

To preview an export including playback positions, run the following in **Activity → Console**. Replace `destination` with the configured server name. Remove `--dry-run` only after reviewing the changes.

```text
state:export --with-progress --dry-run -u main -s destination
```

For faster updates, choose **Backends → Add Webhook** as the main identity. Use the complete generated URL, including its API key. The server must resolve the hostname and trust Umbrel’s certificate. If it cannot, use scheduled tasks. Keep periodic imports active to catch missed events. Jellyfin needs the Webhook plugin. Plex and Emby require the corresponding paid webhook features.

## Access and backups

- Only `/v1/api/webhook` skips the Umbrel login. WatchState requires an API key on that route. The key also grants API access, so keep URLs and diagnostic logs private. Leave **WS_SECURE_API_ENDPOINTS** on and local auto-login off. Keep the Umbrel login enabled.
- The upstream Linux AMD64 and ARM64 image runs as UID and GID 1000 on its own Docker network. Only Umbrel’s app proxy serves the UI. No media folders, Docker socket or direct host ports are required.
- To make a manual backup, stop WatchState and copy the entire `data/config` folder, including hidden files. It contains the database, server credentials, API key, settings and snapshots. Restore it with the original permissions and ownership before starting the app. A WatchState backup does not include video files.

[One-way sync](https://github.com/arabcoders/watchstate/blob/v1.11.1/guides/one-way-sync.md) · [Two-way sync](https://github.com/arabcoders/watchstate/blob/v1.11.1/guides/two-way-sync.md) · [Webhooks](https://github.com/arabcoders/watchstate/blob/v1.11.1/guides/webhooks.md) · [Matching](https://github.com/arabcoders/watchstate/blob/v1.11.1/guides/path-match.md) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
