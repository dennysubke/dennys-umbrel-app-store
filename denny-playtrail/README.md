# Playtrail on Umbrel

A music tracker with listening history, charts and yearly recaps

## First sign-in

Open Playtrail from your Umbrel dashboard and enter the password under **Default credentials**. With one account, the login form only asks for a password. Umbrel supplies the main password at each start.

Use **Settings → Access → Users** to add another listener. The main account is then called `admin`. Each listener has their own history, settings and API keys. Album artwork from any account can appear on the login screen before sign-in. Use Playtrail on a trusted network.

## Connect a player

1. Open **Settings → Connect → API keys**. Create a key for each music app and copy it while it is visible.
2. Select a custom ListenBrainz server in your player and use the key as its token. Copy the HTTPS address shown in Playtrail. The device or container must resolve the Umbrel hostname and trust its certificate.
3. Play a song and check **History**. If the same play arrives from two sources, Playtrail can combine the duplicates.

Use the hostname from the dashboard if it differs from `umbrel.local`. Clients vary in how much of the URL they add themselves.

| Client | Example address |
| --- | --- |
| ListenBrainz client expecting the versioned API | `https://umbrel.local:4110/apis/listenbrainz/1` |
| Navidrome with a configurable `ND_LISTENBRAINZ_BASEURL` | `https://umbrel.local:4110/apis/listenbrainz/1/` |
| Separate multi-scrobbler instance using `LZ_URL` | `https://umbrel.local:4110/apis/listenbrainz` |

For Navidrome, enable **Scrobble to ListenBrainz** in personal settings after configuring its server URL. Connecting Navidrome inside Playtrail is optional and helps identify players and retrieve covers. Follow the [connection guide](https://github.com/limcrfudeag51/playtrail/blob/v0.4.5/docs/connecting.md) for multi-scrobbler and service-specific setup. Playtrail tracks what other apps play. No music library mount or additional Umbrel app is required.

## Privacy and storage

**ONLINE_METADATA** defaults to **true**. For artwork and release years, the app may send artist and album names or music identifiers to Deezer, iTunes, MusicBrainz and Cover Art Archive. Set it to **false** in the Umbrel app settings before importing to disable these four sources. Existing images and separately configured Navidrome connections remain available. Umbrel manages updates. Playtrail's own GitHub update checks are off.

Use **Settings → Data → Import** for listening history from Last.fm, ListenBrainz, Spotify, Maloja or Tidal. Each listener can download a ZIP under **Settings → Data → Backup**. Restoring replaces that listener's data. Recreate API keys and reconnect Navidrome after moving to a fresh server.

For a full backup, stop Playtrail and copy the entire `data/playtrail/` directory, including SQLite databases, pictures, additional accounts and backups. Preserve ownership and permissions when restoring. Treat this copy as private. The server runs as UID and GID 10001 with a read-only root filesystem. A short-lived container without network access sets permissions on the data directory. Only the Umbrel HTTPS proxy exposes the app.

## Source and credits

The official [Playtrail 0.4.5 image](https://github.com/limcrfudeag51/playtrail/releases/tag/v0.4.5) is pinned by its multi-platform digest. The icon and interface come from [Playtrail](https://github.com/limcrfudeag51/playtrail/tree/v0.4.5/app/web/static) under the [project license](https://github.com/limcrfudeag51/playtrail/blob/v0.4.5/LICENSE). Screenshots use a local installation with synthetic history based on [Playtrail's demo](https://playtrail-demo.netlify.app). Artist photos and album artwork belong to their respective owners.

[Upstream documentation](https://github.com/limcrfudeag51/playtrail#documentation) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
