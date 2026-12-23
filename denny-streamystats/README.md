# Streamystats on Umbrel

A dashboard for live Jellyfin streams and watch history

## Connect Jellyfin

1. Open your existing Jellyfin server as an administrator. Under **Dashboard → API Keys**, create a key named **Streamystats**. Copy it once and keep it private.
2. Trust the Umbrel HTTPS certificate on this device. Open [Streamystats](https://umbrel.local:28431/) from your Umbrel and keep **Require Umbrel login** enabled. Substitute your actual Umbrel hostname if you changed it.
3. Enter the server address in **Jellyfin URL** using the table below. Omit the trailing slash and the `/web` path. Leave **Internal URL** empty for the first connection. Paste the key in **Jellyfin API Key** and choose **Create**.
4. Sign in with your Jellyfin username and password. Use a Jellyfin administrator account to see server-wide activity. Allow time for the first library sync.

| Jellyfin location | Jellyfin URL |
| --- | --- |
| Official app on this Umbrel | `http://umbrel.local:8096` with your Umbrel's actual local hostname |
| Another device on a trusted LAN | Its reachable LAN address, for example `http://192.168.1.50:8096` |
| Remote server | Its trusted HTTPS URL, including any base path |

The web service and the sync worker resolve this Umbrel's local hostname through Docker's host gateway. Both services must be able to reach Jellyfin. The browser also uses this address to open titles in Jellyfin. `localhost` points back to each container. If you rename the Umbrel, restart Streamystats and update the saved server URL. Keep the official Jellyfin app's API accessible to Streamystats.

## Explore playback

Check **Active Sessions** to see a stream in progress. **Clients** shows which players account for the most sessions and viewing time. Compare dates under **Watchtime**. Streamystats records sessions through Jellyfin's API without a plugin. To bring in earlier playback records, use the import tools for Jellystat or the Jellyfin Playback Reporting plugin.

AI chat and embeddings are optional. Review which titles, history and prompts your provider will receive before enabling these features. No provider key is bundled. Streamystats does not need your media folders or the Docker socket.

## Storage and recovery

Stop Streamystats before copying `data/postgres` for a manual backup. Protect this folder and your Umbrel recovery information. The database holds API keys, server details and viewing history. The poster cache in `data/cache` can be rebuilt and is excluded from backups. Back up Jellyfin separately.

The sync worker applies migrations before the web interface starts. Take a backup before updating. To return to an earlier release, restore the matching pre-update database as well. If you remove a connection, revoke its API key in Jellyfin when you no longer need it.

## Package details

The package pins the official Streamystats 2.23.0 web and job server images and VectorChord PostgreSQL 17 for AMD64 and ARM64. All run as UID 1000 with read-only root filesystems. Only the authenticated Umbrel proxy serves the dashboard on port 28431. The database uses a dedicated application role. Umbrel derives independent secrets for PostgreSQL, the app role, sessions, internal requests and Next.js server actions.

[Upstream release](https://github.com/fredrikburmester/streamystats/releases/tag/v2.23.0) · [Project documentation](https://github.com/fredrikburmester/streamystats/tree/v2.23.0) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits](NOTICE)
