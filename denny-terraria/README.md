# Terraria Server on Umbrel

This community package runs the unmodified Terraria PC dedicated server from [hexlo’s multi-architecture image](https://github.com/hexlo/terraria-server-docker). The web dashboard is specific to this integration. The game and its tree icon are by Re-Logic. The original icon comes from the Linux dedicated server archive. You need a compatible copy of Terraria on each player’s PC.

## Play on your home network

1. Open Terraria Server from Umbrel over HTTPS. Keep Umbrel authentication enabled. A small Classic world called Pinehaven is generated on first launch. Wait for **Online**.
2. Open **Join game**. Copy your device address, game port and generated game password. Use the local IP of your Umbrel if the device name does not resolve.
3. In Terraria PC 1.4.6.2, choose **Multiplayer → Join via IP**. Select a character and enter the address, port **7779** and game password separately. Journey worlds require Journey characters.

The dashboard uses Umbrel’s HTTPS proxy on port 18279 and needs a trusted connection for clipboard access. Only the game socket is published directly on TCP 7779. Anyone who can reach that port can attempt to join. Share the game password privately and keep the Umbrel login to yourself. For remote play, use a private VPN and the Umbrel address reachable over that VPN. Keep both ports off the public internet.

## Manage worlds

- Use **Save world** to request a save. Wait for the confirmation before downloading the file from **Worlds**.
- **New world** lets you choose a file name, size, difficulty and optional seed. Names use up to 30 ASCII letters, numbers, spaces, underscores or hyphens, beginning with a letter or number. Up to 32 worlds can be registered. The server hosts one at a time.
- **Switch** saves the current world and loads another. Creating a world, changing the player limit or generating a new password also restarts the game and disconnects players. The player limit starts at eight. Larger worlds and more players use more memory.
- Use **Settings** to rotate the game password when a player leaves the group. The password survives normal restarts. Only users with dashboard access can reveal it.
- World downloads are vanilla .wld files. Character files remain on the players’ devices. Keep an independent backup before switching server versions.

## Storage and recovery

Enable Umbrel backups for the full app. For manual recovery, stop the app first and preserve both folders in the app’s data directory. Keep an untouched copy of the current data. Restore a matching pair of folders with their original ownership and permissions before starting the app again.

| Path | Contents |
| --- | --- |
| `data/worlds` | Worlds, Terraria’s rolling .bak files and ban list |
| `data/settings` | World registry, player limit, private game password and launcher settings |

For a single-world recovery, stop the app and copy a known good .wld file over the corresponding registered world file after backing it up. Leave the file name unchanged and retain ownership by UID 1000. Never replace a live world. If a world fails to load, check the game log in Umbrel and restore the last known good copy. Server and client versions must match after an update.

## Runtime

The public multi-architecture images are pinned by digest. AMD64 uses the bundled Linux executable. ARM64 runs TerrariaServer.exe on the image’s native Mono runtime. GameNetworkingSockets and UPnP are off on both architectures. This package targets direct PC connections without mods or console crossplay.

The web service runs as UID 1000 on a private network with the Umbrel proxy and has read-only access to the worlds. The game service uses a separate bridge and reads a validated settings snapshot. It accepts a fixed save request instead of exposing an administrative console. Its startup script copies the binaries from the image’s root-only directory to temporary storage and uses SETUID and SETGID to drop to UID/GID 1000 before loading a world. Neither service needs the Docker socket. The entrypoint forwards a normal shutdown as the Terraria save-and-exit command. Allow it to finish before powering off the device.

Report packaging issues in [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store/issues). Never include the contents of the settings directory in an issue.
