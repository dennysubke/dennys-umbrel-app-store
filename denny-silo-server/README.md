# Silo Server on Umbrel

A media server for streaming your own movies and TV shows

This independent community package runs the unmodified [Silo Server 0.24.2 image](https://github.com/Silo-Server/silo-server/releases/tag/v0.24.2) on AMD64 and ARM64. It includes the web player, PostgreSQL with pgvector, Redis and FFmpeg. Use the same profile to continue playback on another browser.

## First movie

1. In Umbrel Files, create **Downloads → Silo → Movies**. Add a film, for example `Movies/Harbour (2026)/Harbour (2026).mp4`. For series, use a separate **Shows** folder. You can also select your existing media folder in the app’s Umbrel settings.
2. Keep **Require Umbrel login** on. Open Silo Server from your dashboard over HTTPS, normally at [umbrel.local](https://umbrel.local:8498). Give the database a few minutes on first start. Trust the Umbrel certificate on your device if prompted.
3. Create the first administrator with your own username, email and password. Keep the two logins separate. The first Silo account controls the server.
4. Choose local media in the setup wizard. For a Movies library pick `/mnt/media/Movies`. For a Series library pick `/mnt/media/Shows`. If you selected a folder containing only movies in Umbrel, choose `/mnt/media` itself. Folder names are case-sensitive.
5. Scan the library. Silo reads local NFO metadata, poster.jpg and fanart.jpg alongside your videos. For online artwork, configure a metadata provider in Silo. External providers can receive title and lookup information.

## Playback and access

The media folder is read-only. Changing the folder in Umbrel changes what Silo sees at `/mnt/media`. Check the library paths before rescanning. Give each viewer a profile for separate progress and favorites. The time zone defaults to UTC. You can change it to an IANA name such as `Europe/Berlin` in Umbrel.

The supported entry point is the web player through the Umbrel HTTPS proxy. Its dedicated Docker network isolates the upstream service from the shared app network while allowing outbound metadata requests. The package publishes no direct service, client, discovery or database ports. Native clients that cannot pass Umbrel login cannot use this endpoint. Jellyfin and Audiobookshelf compatibility listeners, Silo Sync and LAN discovery are disabled by default.

Direct Connections and automatic router port mapping are off on a new installation. A read-only startup hook runs the image’s database initializer and uses Silo’s own migrations before the first account is created. It supplies these two defaults so the server can start without external STUN checks. Existing administrator choices are preserved. These network options are independent of direct playback in your browser.

Compatible media plays directly. FFmpeg can remux or transcode other files. The GPU permission lets umbrelOS provide supported devices where available, without requiring a GPU at install time. Check the playback settings on your hardware. Software conversion of high-resolution video can be CPU intensive.

## Data and recovery

- `data/config` holds the PostgreSQL cluster, Redis state, local artwork, settings, plugins and application data. The upstream supervisor prepares the service accounts on startup. Silo reads your files as UID and GID 1000.
- `data/downloads` holds prepared downloads. Set a storage budget in Silo if you use this feature.
- `data/transcode` holds temporary video segments. Allow free space for conversion and downloads.

Silo is pre-1.0 and database migrations may change. Stop the app before a manual filesystem backup and save the entire data directory, preserving ownership and permissions. Back up your original media separately. Keep your Umbrel recovery material safe and separate. The server uses the per-app Umbrel seed as its SECRET_KEY. Restoring the database with a different key can make encrypted credentials unreadable. Keep the same app ID and key on restore. Update through the Community Store.

[User guide](https://siloserver.org/docs/) · [Source](https://github.com/Silo-Server/silo-server/tree/v0.24.2) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
