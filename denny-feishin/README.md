# Feishin on Umbrel

A browser music player for your own streaming server

## Connect a library

Open Feishin through Umbrel. Choose Navidrome, Jellyfin or a compatible Subsonic server. Give the connection a name, enter the URL your **browser** can reach, and sign in with a dedicated listener account. Open Albums, choose a record and press Play. The server must support browser requests from your Feishin origin and a format the browser can play. An HTML sign-in redirect from another proxy is not a music API. Never disable a login or TLS validation to make it work.

## Privacy and storage

Use trusted HTTPS on both sides. The web player keeps connections and preferences in browser storage. Clearing site data removes local setup; sign out on shared devices. The app has no music volume and no server-side library to back up. Back up your library at its source. Runtime configuration is rebuilt in memory on startup. Umami analytics are disabled. Upstream release notes, optional metadata providers and remote artwork may contact external services. Desktop-only playback engines and system integration are not available.
