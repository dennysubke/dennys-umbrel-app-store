# Rumpus on Umbrel

[Rumpus](https://github.com/rodwilco/rumpus) turns one browser into a shared game board. Each player uses a separate phone, tablet or browser window to answer and vote. Games and prompts are in English. This package runs on AMD64 and ARM64.

## Start a game

1. Install Rumpus from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). The first start needs internet access to download the runtime.
2. Open Rumpus from the Umbrel dashboard on a TV or a computer connected to it. This opens the [host screen](http://umbrel.local:13044/host) and creates a room. Leave this tab open.
3. On the same network, open the player address shown on the TV. With the default Umbrel hostname this is [umbrel.local:13044/play](http://umbrel.local:13044/play). Enter the four letters on the TV and choose a unique nickname. The host can play on a phone too.
4. Wait for everyone to join before selecting a game. When a game ends, choose another on the TV to keep the same group.

| Game | Players | How to play |
| --- | --- | --- |
| Trivia Blast | 2–8 | Pick the correct answer quickly to earn bonus points. |
| Quiplash | 2–8 | Write an answer and vote for someone else’s reply. |
| Fibbage | 2–8 | Invent a plausible answer, then try to spot the truth. |
| Cards Against Humanity | 3–8 | Take turns picking the funniest card. Rumpus includes its own small sample deck. |

## Network and privacy

Use a trusted LAN. Both the shared screen and phone controls are available without an Umbrel login. Anyone with access can create a room. The four-letter code lets people join a lobby and is visible on the shared display. Keep the app off the public internet and avoid port forwarding. If you enable **Require Umbrel login** in the app settings, every player needs access through Umbrel.

If your TV cannot resolve `umbrel.local`, open the host page using your Umbrel’s LAN IP in place of the hostname. Phones should use the address on that screen. HTTPS is also available on the same port with the Umbrel certificate trusted on each device. If a browser cannot connect, check that the Wi-Fi network allows devices to reach your Umbrel and that WebSocket connections are allowed.

Keep the browsers awake. Refreshing a phone removes that player. Closing or refreshing the host tab ends the room. Starting a new game resets scores, and restarting or updating the app clears all rooms. There is no account database or saved game history.

## Package details

The installer checks the SHA-256 digest of the [Rumpus 0.1.0 source archive](https://github.com/rodwilco/rumpus/tree/bf946fcc4f0dc099072d54b9d4f2ab94e36a97cb) before unpacking it. It keeps the original game code and uses the [community lockfile](package-lock.json.template) for patched dependencies within the upstream version ranges. npm installs only production packages with lifecycle scripts disabled.

The installer caches the runtime in `data/runtime`. Subsequent starts reuse it offline. The cache can be rebuilt and is excluded from backups. The game server runs as an unprivileged user on an internal network and mounts the runtime read-only. Its container log is disabled because Rumpus prints room codes and nicknames.

Rumpus is licensed under [AGPLv3](https://github.com/rodwilco/rumpus/blob/bf946fcc4f0dc099072d54b9d4f2ab94e36a97cb/LICENSE). Report [packaging problems](https://github.com/dennysubke/dennys-umbrel-app-store/issues) or [upstream game issues](https://github.com/rodwilco/rumpus/issues) separately.
