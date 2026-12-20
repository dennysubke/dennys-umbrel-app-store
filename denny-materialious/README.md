# Materialious on Umbrel

[Materialious](https://materialio.us/) lets you watch public YouTube videos, follow channels and build playlists without signing in to Google. This package runs the [full web edition](https://github.com/Materialious/Materialious/blob/1.19.14/docs/DOCKER-FULL.md) with its own account system. The same pinned [1.19.14 image](https://hub.docker.com/r/wardpearce/materialious-full/tags?name=1.19.14) supports AMD64 and ARM64.

## First visit

1. Open Materialious from the Umbrel dashboard. The default address is [https://umbrel.local:18951](https://umbrel.local:18951). Use the hostname shown by Umbrel and trust its local certificate authority on each device.
2. Select **I need to register**. Enter the exact username **admin**, choose a unique password and select **Create account**. This name grants administrator access. No account or password is preset. Give the browser time to finish signing in and keep your password safe.
3. Once everyone who needs an account has registered, open **Materialious → Settings** in Umbrel and set **PUBLIC_REGISTRATION_ALLOWED** to **false** under **Environment variables**. Save the change. Existing accounts can still sign in.
4. Search for a channel and subscribe to it. Your home feed starts empty. Open **Playlists** to create a private playlist and sign in with the same Materialious account on a second device to see it there.

Keep **Require Umbrel login** enabled. It protects the setup screen, registration and every API route. The account named admin must be claimed before sharing access. The extra proof-of-work challenge is off behind this login, while the application's rate limits remain active. Keep this installation private. Native clients that cannot sign in to Umbrel may be unable to use this instance.

## Video sources

New browsers start with **YouTube (Experimental)**. No separate Invidious installation or API key is required. Video requests need internet access. YouTube can limit playback by network, region or video. This package does not archive a copy of every video.

- If playback fails, open **Settings → Player → Playback fallback**. The optional **YouTube embed fallback** loads the YouTube player directly in your browser and can reveal your device’s IP address to YouTube. It is off by default.
- **SponsorBlock** can skip sponsored segments. **DeArrow** can replace titles and thumbnails. **Return YouTube Dislike** can display dislike counts. When active, these integrations contact their respective providers. Review the options in Materialious settings.
- To use your own Invidious instance, set **PUBLIC_DEFAULT_INVIDIOUS_INSTANCE** in Umbrel to its trusted origin, for example `https://videos.example.org`. Omit the trailing slash. This adds the host to the proxy's allowed destinations. In Materialious, open **Settings → Interface**, select **Invidious** and check the instance address. Existing browsers keep their saved choices. See the [companion configuration](https://github.com/Materialious/Materialious/blob/1.19.14/docs/DOCKER-FULL.md#companion-support) if applicable.
- For a custom HTTPS hostname, set **ORIGIN** to the exact browser origin, including any nonstandard port. Leave it unset to follow the local Umbrel hostname automatically. Preserve the host header and the Umbrel login gate.

## Data and backups

The account database lives in `data/library/materialious.db` within the app's movable storage. Back up the entire `data/library` folder while the app is stopped. It includes account records, subscriptions, private playlists, synced settings and watch history. Protect backups and keep your login credentials. Some preferences and session data also live in each browser. Materialious defaults to 365 days of watch history.

The server runs as UID and GID 1000 on its own Docker network with a read-only system filesystem. The Umbrel gateway is the only entry point. The application uses an Umbrel-derived session secret. Only the data folder and temporary storage are writable.

[Source and license](https://github.com/Materialious/Materialious/tree/1.19.14) · [Original icon](https://github.com/Materialious/Materialious/blob/1.19.14/branding/MaterialiousAppIcon.svg) · [Original interface previews](https://github.com/Materialious/Materialious/tree/1.19.14/previews) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
