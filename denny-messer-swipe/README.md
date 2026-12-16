# Messer Swipe on Umbrel

[Messer Swipe](https://github.com/jakobbjelver/messer-swipe) helps you pick a movie or show from a shared shortlist. The app runs on AMD64 and ARM64. It works without a second Umbrel app.

## Choose a catalogue

Open Messer Swipe from Umbrel, usually at `https://umbrel.local:14321`. Trust the local Umbrel certificate and sign in to Umbrel on each device. There is no separate default password for Messer Swipe.

- **Jellyfin** — Enter the full URL your Umbrel can reach, such as `http://192.168.1.40:8096`, and sign in with a Jellyfin account. Use the server’s LAN address. Inside the container, `localhost` points back to Messer Swipe. Prefer HTTPS with a trusted certificate. Plain HTTP leaves the connection from Messer Swipe to the server unencrypted.
- **TMDB** — Select TMDB, paste your [API Read Access Token](https://www.themoviedb.org/settings/api) and choose a display name. This mode needs internet access. You can browse without a media server. The shorter API key is a different credential.
- **Plex and Emby** — Both integrations are experimental upstream.

The first account to sign in for a provider with account authentication becomes its Messer Swipe administrator. Sign in yourself before inviting others. The app can show recommendations and matches. Playback requires access to the selected title elsewhere.

## Start a session

1. Open the people icon and create a session. Choose whether a match needs two likes or a vote from every member.
2. Share the link or four-character code with the group. Use the same provider and, for a library, the same server URL on each device.
3. Swipe right to like or left to pass. On a keyboard, use the right and left arrow keys. You can cap the number of matches or votes.

The Umbrel login protects all routes, including invitations. Only use devices you trust with access to Umbrel. Never share the dashboard password. If you enable guest access inside Messer Swipe, guests can browse through the host’s account for that session.

## Settings and backups

- Local server addresses are allowed so a household can use Jellyfin on its LAN. Anyone with access through Umbrel can direct the app to a server on that network. Keep the installation private. For a TMDB-only setup, turn off `ALLOW_PRIVATE_PROVIDER_URLS` in Umbrel’s advanced app settings.
- `TMDB_DEFAULT_REGION` defaults to `DE`. Set the two-letter country code for your streaming region, for example `GB` or `US`.
- The app proxy listens on TCP 14321. The application runs as UID and GID 1000 on a separate Docker network. Its internal port 4321 is unpublished. Umbrel supplies the session secret. Only the data directory and temporary caches are writable.
- Stop the app before copying `data/swipe` manually. Keep the entire folder private. It contains the SQLite database, session and provider information, and may hold a local API token. Protect backups like credentials. Restore the directory before restarting the app. A different Umbrel seed invalidates saved cookies and can require you to enable guest access again.

[Upstream configuration](https://github.com/jakobbjelver/messer-swipe/blob/v2.7.0/docs/configuration.md) · [Release notes](https://github.com/jakobbjelver/messer-swipe/releases/tag/v2.7.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
