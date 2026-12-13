# Hypersomnia for Umbrel

Host [Hypersomnia](https://github.com/TeamHypersomnia/Hypersomnia), a competitive top-down shooter, on your own network. The browser files, dedicated game server, server list and WebRTC signaling service all run on your Umbrel. The local server is not advertised to the public Hypersomnia network.

## Play

1. Install the app and open its HTTPS address on port **8977**. Install/trust your Umbrel local HTTPS certificate on every computer that plays.
2. Enter a nickname and choose **Join your server**. Use a keyboard, mouse and a WebGL 2 capable browser.
3. Share that same address with friends on your network. The default server has **16 places**, **6 bots**, and a rotation of **de_cyberaqua**, **de_silo** and **fy_minilab**.
4. The start page also opens the interactive tutorial, shooting range, map editor and original game menu.

Use WASD to move, the mouse to aim, left click to fire and Esc for the game menu. Mobile devices can open the start page, but this package is intended for desktop controls and does not add touch controls.

The matching **4.5.0 desktop client** can also connect directly to your Umbrel's LAN address on UDP port **8412**. A public server-browser listing is not required for direct connections.

## Network requirements

| Port | Protocol | Purpose |
| --- | --- | --- |
| 8977 | HTTPS/TCP | Umbrel app gateway, browser files, local server list and WebSocket signaling |
| 27016 | UDP | Browser gameplay through WebRTC |
| 8412 | UDP | Native desktop client gameplay |

The game needs a direct connection to the host's UDP port. Guest Wi-Fi isolation and local firewalls can block it. A Tor onion address or an HTTP-only tunnel cannot carry the UDP game traffic. Remote Internet hosting is not configured by this package.

Anyone who can reach the game on your network can join without an Umbrel account. Keep it on a trusted network, or set a game password in the private configuration described below. The private master has no host ports. Only the game service joins a network with a route back to LAN clients; the web and master services use internal networks.

The host's LAN IPv4 is detected when Umbrel starts the app. Restart the app after the host address changes. The native networking patch adds that published address to WebRTC candidates and retains the original candidates. UDP is mapped one-to-one, with the upstream UDP multiplexer explicitly enabled.

## Saved data

The following paths are inside this app's data directory:

| Path | Contents |
| --- | --- |
| `data/server/user/conf.d/10-server.json` | Editable server name, slots, maps and bot settings; seeded once |
| `data/server/user/conf.d/20-private.json` | Optional password and administrator settings you create |
| `data/server/user/.keys/` | Persistent server identity |
| `data/server/user/runtime_prefs.json` | Settings changed from the game's administration panel |
| `data/server/user/custom/maps/` | Custom maps installed on the dedicated server |
| `data/server/user/server_bans.json` | Server bans |
| `data/server/logs/` | Native game logs |
| `data/master/` | Private master service state and logs |

Player identities, preferences and editor projects are saved in each browser's local storage/IndexedDB. Keep the same browser and site address to retain them; browser storage is not part of an Umbrel app-data backup. The package uses self-signed local player accounts. Steam linking, public matchmaking, leaderboards and community map downloads are not part of this local setup.

Stopping, updating or restarting the app ends active matches. Server configuration and identity survive a restart and an update.

## Configure the server

Edit `data/server/user/conf.d/10-server.json` and restart the app. The initial file contains:

```json
{
  "server_start": {"slots": 16},
  "server": {
    "server_name": "Hypersomnia on Umbrel",
    "map_cycle": ["de_cyberaqua", "de_silo", "fy_minilab"],
    "map_cycle_random": true,
    "bots": true,
    "bot_difficulty": "PROGRESSIVE",
    "bot_quota": [6]
  }
}
```

For a password, create `data/server/user/conf.d/20-private.json`, readable only by the app owner (UID/GID **1000:1000**, mode **0600**):

```json
{
  "server_private": {
    "server_password": "replace-with-your-game-password",
    "admin_profiles": []
  }
}
```

To become an administrator, copy your local account ID from **Settings → Account → Copy account id**, then add an entry such as `{"account":"YOUR_ACCOUNT_ID","rcon":"MASTER_RCON"}` to `admin_profiles`. Use your account ID, never a nickname. Restart the app, join the server and open its administration panel from the game menu.

Settings changed in the administration panel are kept in `runtime_prefs.json` and override `conf.d` on subsequent starts. Remove the corresponding preference when you want a file setting to take effect again. The package applies transport settings last so saved preferences cannot change the published ports or register the server publicly.

For custom maps, export the map project from the editor and place the map's folder in `data/server/user/custom/maps/`. Add its name to `map_cycle` or select it through the administration panel. Browser editor projects are not automatically copied to the dedicated server.

See the [upstream server reference at the pinned revision](https://github.com/TeamHypersomnia/Hypersomnia/blob/6388105856a7d93d1b322f137c3a8a65bea76277/README_SERVER.md) for game rules and administration options. Automatic game updates remain disabled so the local browser and native server stay on matching versions.

## Packaging and source

- Upstream: **4.5.0**, commit [`6388105856a7d93d1b322f137c3a8a65bea76277`](https://github.com/TeamHypersomnia/Hypersomnia/commit/6388105856a7d93d1b322f137c3a8a65bea76277).
- Native server builds use separate AMD64 and ARM64 runners, with upstream strict floating-point settings preserved. The official x86-only AppImage is not used by the installed app.
- The version generator runs from the pinned source checkout, so its game protocol is correctly generated as 4.5 rather than an unversioned build.
- The browser engine is rebuilt from the same pinned source revision. Its connection clock is synchronized immediately before the game handshake, so slow graphics initialization or signaling does not consume the handshake deadline. Normal connection timeouts remain unchanged. Browser code and bundled content are built from the pinned source tree. Its packaged runtime assets are compared with the checksum-verified official 4.5.0 package. Installations do not depend on mutable `play.hypersomnia.io` assets.
- Installation downloads prebuilt archives and verifies their fixed SHA-256 checksums. No C++ compilation, privileged container, host network, Docker socket or GPU is needed on Umbrel.
- The local launcher enforces private signaling, disables updates and external arena downloads, and preserves server data. Browser integration directs the game to the private server list and disables the public identity broker, geolocation lookup and STUN/TURN services.

The [pinned game files and source](https://github.com/dennysubke/dennys-umbrel-app-store/tree/878257e27d0374da2e1ceed3d6d200e062faa5d1) live on a separate branch so the catalog stays small. The installer only downloads the matching server and the shared browser client. To retrieve the exact modified source, follow the instructions in that branch. The retrieval script checks the upstream revision, fetches its pinned submodules, applies the modified files and verifies the SHA-256 digest of every source file from each build.

To rebuild from a checkout of this store, run the following commands at the repository root. Build the server on the target architecture. The WebAssembly build uses the pinned AMD64 Emscripten SDK and runs on either client architecture.

```sh
docker build -f denny-hypersomnia/hooks/build/Dockerfile.source -t hypersomnia-native:test denny-hypersomnia/hooks/build
bash .github/tests/hypersomnia-build/smoke-native.sh hypersomnia-native:test
docker build -f denny-hypersomnia/hooks/build/Dockerfile.web-source --target artifacts --output type=local,dest=./hypersomnia-output denny-hypersomnia/hooks/build
```

[Build scripts and integration](hooks/build/) include the networking and clock patches. The [asset report](https://github.com/dennysubke/dennys-umbrel-app-store/tree/878257e27d0374da2e1ceed3d6d200e062faa5d1/source/web/toolchain/content-report.json) records the comparison with the official game content. Both the start page and game provide a **Source code** link. Hypersomnia is licensed under [AGPL-3.0](hooks/build/LICENSE); bundled assets and dependencies retain their upstream attribution.

The [installation workflow](../.github/workflows/hypersomnia.yml) boots umbrelOS, installs the package, checks two simultaneous players through the published LAN UDP port, deliberately delays the second browser's real signaling traffic beyond the old five-second clock failure, and verifies persisted server state after restarting on AMD64 and ARM64.
