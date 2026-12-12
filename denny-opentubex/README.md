# OpenTubeX on Umbrel

A customizable YouTube player with subscriptions and playlists in your browser

## Get started

1. Install **OpenTubeX** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Launch it from the dashboard over HTTPS and sign in to Umbrel if prompted.
2. Choose **Start fresh** or **Import data**. You can import subscriptions from a [Google Takeout export](https://opentubex.org/docs/google-takeout/) or restore an OpenTubeX backup.
3. Search for a channel and subscribe, or paste a YouTube video link into the search box. The first video can take about a minute to become available while the video service starts.

OpenTubeX uses its own Invidious instance on your Umbrel. No separate Invidious installation, Google login or YouTube API key is required. Search results and channel pages load through Invidious. Leave **Proxy videos through Invidious** on to route playback through your server as well. If you turn it off, your browser contacts YouTube directly.

## Keep your library

OpenTubeX stores subscriptions, playlists, watch history and settings in the browser you use. Each browser profile and web address, including the port, has a separate library. Use the same HTTPS address each time. Private browsing may discard your library when you close the window.

Before clearing site data or changing devices, open **Settings → Data & storage → Data → Export backup**. Save the ZIP and use **Import backup** in the other browser. For ongoing updates between devices, see [OpenTubeX sync](https://opentubex.org/docs/sync/).

Umbrel backs up server data separately. The app’s movable data folder contains the Invidious database in `data/postgres` and the video companion cache in `data/companion-cache`. A server backup cannot restore browser data.

## If videos do not play

If you see “Companion is starting”, give the service a minute to initialize. If the message persists, restart OpenTubeX in Umbrel. The [Invidious Companion project](https://github.com/iv-org/invidious-companion/issues/413) has reports of intermittent startup failures that can prevent video playback even when the interface opens.

For direct playback in a supported browser, OpenTubeX offers an optional [Local API extension](https://github.com/OpenTubeX/OpenTubeX/tree/v0.38.6-beta/browser-extension#install). Read the permission notes before installing it. Its YouTube request rules apply to the hostname you add, including its other ports and subdomains. YouTube receives requests from your browser’s IP address.

1. Follow the project’s installation instructions and open the extension options.
2. Add the HTTPS address you use for OpenTubeX and reload the app.
3. Under **Settings → Advanced → Providers**, set **Preferred API backend** to **Local API** if you previously selected another provider.

See the [web app guide](https://opentubex.org/docs/self-hosting/) for browser limitations and the [data guide](https://opentubex.org/docs/importing/) for backup formats.

The app uses the upstream web release for AMD64 and ARM64. Only the authenticated Umbrel proxy serves the app on port 8937. Umbrel derives three separate secrets for PostgreSQL, Invidious and its companion.

[OpenTubeX](https://github.com/OpenTubeX/OpenTubeX) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
