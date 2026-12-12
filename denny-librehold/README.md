# LibreHold on Umbrel

A multiplayer strategy game where villages grow into castles

Open **LibreHold** from the Umbrel dashboard on umbrelOS 2.0 or later. Use the HTTPS link and follow Umbrel’s certificate setup on each device. The game runs in English or Polish.

## Play your first game

- **Quick match**. Choose **Play now** to start as a guest. An instant world lasts an hour. You begin with a developed village, and bots fill out the map.
- **Private game**. Create a player account. In **Lobby**, select **Host a game**, choose a length of 30 to 120 minutes, set the number of seats and bots, then choose **Create the game**. Share the link or QR code privately. Press **Start** when the players have joined. The host watches the full map and controls the match. To play a village yourself, open the invitation in a separate browser profile as a player.
- **Long world**. Log in as `admin` with the app password under **Default credentials** in Umbrel. Open **Admin panel** and select **Worlds** to create a persistent world. Registered players can join from the lobby. The server keeps running when you close your browser.

## Who can join

LibreHold handles sign-in. Anyone who can reach the app can register, play a guest match or browse public worlds without signing in to Umbrel. A private game is unlisted. Anyone with its link can join while seats are open unless you select **Registered players only**. Use **Replace the link** to invalidate an invitation. Players who already joined keep their seats.

Keep this installation on a trusted network. A local invitation works only where the device can resolve and reach your Umbrel address. The game uses HTTPS and WebSockets on the same port, 8954. You do not need to publish database ports or forward a separate game port.

## Data and updates

This is an alpha release. Back up the entire app with Umbrel before updates, as upstream may reset accounts or worlds. PostgreSQL 18 stores accounts, sessions and worlds in `data/postgres`. Valkey keeps temporary rate counters in memory. The app creates an administrator only on the first start of an empty database. Keep any password you change, as Umbrel continues to show the original one.

The package runs the unmodified [LibreHold 0.11.0 image](https://github.com/librehold-game/librehold/pkgs/container/librehold) on AMD64 and ARM64. Umbrel sends requests to the game on internal port 8080. PostgreSQL and Valkey use a private network and independent per-install passwords. All three images are pinned by digest.

## Project and credits

© 2026 Szymon Kocur and contributors. See the [source and release](https://github.com/librehold-game/librehold/tree/v0.11.0), [code terms](https://github.com/librehold-game/librehold/blob/v0.11.0/LICENSING.md) and [artwork terms](https://github.com/librehold-game/librehold/blob/v0.11.0/LICENSE-ART.md). Keep play free and ad-free. The store icon is an independent illustration. Gallery previews show the interface with the original artwork textures disabled for the captures only.

[Game guide](https://github.com/librehold-game/librehold/blob/v0.11.0/docs/gameplay.md) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
