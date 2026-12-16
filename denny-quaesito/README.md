# Quaesito on Umbrel

Host a pub quiz on the big screen and let teams answer from their phones. [Quaesito](https://ggirelli.github.io/quaesito/) includes a demo, eight question types, a searchable library and a test mode with simulated phones.

## First game

1. Install the app on umbrelOS 2.0 or later. Give it internet access for the first start. It downloads about 24 MB from the [upstream release](https://github.com/ggirelli/quaesito/releases/tag/v0.8.3). Subsequent starts can use the verified local copy.
2. On the host screen, open Quaesito from Umbrel, usually at `https://umbrel.local:18483/admin`. Enter the **app password** from Quaesito’s settings in Umbrel. There is no username.
3. Pick **Test** beside **Demo quiz** to rehearse, or **Start** to open a live lobby. You can limit the number of teams and turn off team picture uploads.
4. Ask each team to scan the QR code on one phone. They can also open `https://umbrel.local:18483/` and enter the six-digit code. Replace `umbrel.local` with your device’s name. Press **Start the quiz** once the teams are in.
5. Use the right arrow to advance and **P** to pause. Download the results as CSV or print them before ending the session. **Help** opens the guide stored on your Umbrel.

## Network and access

Use a trusted local network. Phones need to reach your Umbrel and trust its local HTTPS certificate. Test with a phone before the event. Guest Wi-Fi isolation and networks without local hostname resolution can prevent joining. If you use another trusted local address, set `QUAESITO_PUBLIC_URL` in the advanced app settings to its full HTTPS origin, including the port. This changes join links and QR codes. It does not configure DNS or certificates.

Keep **Require Umbrel login** enabled. Players can use the home and join pages, assets, media, game API and player WebSocket without an Umbrel account. The host screen, admin API, host socket, imports and exports remain behind Umbrel. Quaesito also checks the host’s app password and session. Treat the join code as an invitation and use only media you can share with everyone who can reach the app.

Upstream normally accepts quiz imports and editor media only on the server itself. Inside the container, Nginx delivers these four upload routes to the local server for signed-in hosts. It requires a local forwarding address from the gateway and rejects cross-site submissions. Quaesito still requires a valid admin token. Ordinary requests retain the forwarded address. Further proxies can obscure client addresses. Keep this installation off the public internet and avoid public tunnels. Read the [upstream security notes](https://ggirelli.github.io/quaesito/deployment/) before use.

## Storage and updates

- `data/app` contains quizzes, library edits, media, live games and admin tokens. Stop the app before copying this folder for a private backup. A quiz export contains just one quiz and its media.
- `data/cache` holds the compressed Linux archive. Each start checks the SHA-256 digest for AMD64 or ARM64 before unpacking into private temporary storage. A missing, outdated or damaged archive requires another download. Updates come through the community store.
- The [official Nginx image](https://hub.docker.com/_/nginx) is pinned to its multi-platform digest. Both processes run as UID and GID 1000 with a read-only root filesystem. Only the Umbrel gateway serves the web port. Quaesito itself listens on the container’s loopback interface.

[Source and MIT license](https://github.com/ggirelli/quaesito/tree/v0.8.3) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
