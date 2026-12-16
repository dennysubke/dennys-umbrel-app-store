# Tracearr on Umbrel

Monitor live streams, watch history, account activity and library usage across Plex, Jellyfin, Emby, tofa and Silo. You need at least one reachable media server to collect activity. It can run on your Umbrel or another machine.

## First launch

1. Open Tracearr from Umbrel. This package uses the Umbrel HTTPS address on port 30293. Use Umbrel’s local certificate setup on the device you browse from.
2. Select your media server type. Create the owner account with a username, email address and password. Plex and tofa also offer their own sign-in flows. The first owner is the only owner, so keep **Require Umbrel login** on during setup.
3. Enter the server URL that Tracearr can reach, including its scheme and port. Use the actual LAN address of the server. For example, a Jellyfin server running at `192.168.1.25` on port 8096 has the URL `http://192.168.1.25:8096`. Inside the app, `localhost` points back to Tracearr.
4. For Jellyfin or Emby, create a dedicated API key under **Dashboard → API Keys** on the media server. Paste it into Tracearr. A URL that redirects clients to a separate sign-in page cannot serve as the API endpoint. With Silo use the pairing flow.
5. Import existing watch history if desired. To add or change a server later, open **Settings → Servers → Connections**. Play a video and check **Now Playing** on the dashboard.

Choose the time zone for scheduled jobs in Umbrel’s app settings. The default is UTC.

## Access and privacy

Umbrel protects the entire app, including setup, API endpoints and live connections. There is no shared default password. Tracearr uses its own owner login after the Umbrel login. The mobile app, external API clients and links meant for other viewers cannot use the Umbrel session automatically. Keep the extra login enabled for a private installation.

Tracearr can store viewing history, IP addresses, device information and estimated locations. Tell viewers what you track, restrict access to the owner and protect exported backups. Configure notifications only for destinations you trust.

## Storage and recovery

| App data directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 18 with TimescaleDB and Toolkit, users, servers and history |
| `data/redis` | Persistent Redis queue and job data |
| `data/backup` | Database snapshots created inside Tracearr |
| `data/image-cache` | Replaceable poster cache, excluded from Umbrel backups |

Use Tracearr’s backup feature and download a copy to a different device before a migration. Protect your Umbrel recovery information as well. Database, queue, session and encryption keys derive separately from the Umbrel seed and app ID. A backup moved to a different seed may require re-entering notification credentials. Avoid copying a running PostgreSQL directory as a database export.

## Package details

The web service listens on port 3000 behind Umbrel. Only the web service can reach both the media network and the private database network. The package publishes no raw ports and mounts no media folders or Docker socket. All three images are pinned to multi-platform manifests for AMD64 and ARM64.

[Tracearr documentation](https://docs.tracearr.com/getting-started/first-server) · [Upstream source and license](https://github.com/connorgallopo/Tracearr/tree/v3.3.3) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
