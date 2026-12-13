# Tiny Strike on Umbrel

Host [Tiny Strike](https://github.com/guyz/tinystrike) for up to ten players on your network. Your Umbrel serves the game, manages rooms and saves player careers. The browser renders the maps and one active player runs the match simulation.

## Play your first match

1. Install Tiny Strike from the community store. The first build downloads the pinned source archive and dependencies. Allow a few minutes and keep your Umbrel online until installation finishes.
2. Open the app from Umbrel in a WebGL 2 browser. The usual address is `https://umbrel.local:8993`. Use the hostname shown on your dashboard and trust the Umbrel certificate on every device.
3. Choose a map and select **Play vs Bots** for a solo match. For a group, open **Play Online**, enter a callsign and select **Create Room**.
4. Ask friends to open the same address. They can choose a room under **Live Rooms** or enter the six-character room code and select **Join Code**. Choose **Humans Only** for a match with at least one player on each team. **Humans + Bots** fills open slots and can start with one human. The host selects **Start Match**.

Anyone who can reach the app can play without signing in to Umbrel. Room codes identify games and public rooms appear in the directory. Keep the app on a trusted network and avoid forwarding the port to the internet.

## Keep your career

Each browser stores a private progress key. Save it from **Profile → Career Recovery & Backup** before changing devices, hostnames or browsers, or clearing site data. Anyone with the key can use that career. There is no password reset. Controls and display preferences stay in your browser.

The server stores careers, results and rankings in `data/game/leaderboard.json`. To back up the server, stop the app and copy `data/game`. To restore it, stop the app, preserve the current directory separately and put the backup back with owner and group 1000. Start Tiny Strike and check your profile. Keep the client keys separately. Restarting ends active rooms and matches.

## Package details

The [1.0.0 source](https://github.com/guyz/tinystrike/commit/04db555c4fc9f43fef3325c37930ad97a0c27aa3) and multi-platform Node.js base image are pinned by SHA-256. The [build](hooks/build/Dockerfile) uses the upstream lockfile with install scripts disabled. The upstream browser build includes Three.js and the local models. The Node server serves only that public directory and handles the API and WebSocket on the same origin. The trailers and development tools stay out of the runtime image.

The game runs as UID and GID 1000 on an internal network with a read-only root filesystem. Only the Umbrel proxy exposes a port. AMD64 and ARM64 use the same build instructions.

The icon and gallery use the game's Quaternius character models. The gameplay view comes from the [upstream recording](https://github.com/guyz/tinystrike/blob/04db555c4fc9f43fef3325c37930ad97a0c27aa3/trailer-graphics-2026-07-27.mp4). The menus show the packaged game with sample players and rooms.

[Source license](https://github.com/guyz/tinystrike/blob/04db555c4fc9f43fef3325c37930ad97a0c27aa3/LICENSE) · [Asset credits](https://github.com/guyz/tinystrike/blob/04db555c4fc9f43fef3325c37930ad97a0c27aa3/ASSETS.md) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-tinystrike) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
