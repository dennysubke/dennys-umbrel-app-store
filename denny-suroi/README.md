# Suroi for Umbrel

Host [Suroi](https://github.com/HasangerGames/suroi) for friends on your network. The browser client, matchmaking and game servers all run on your Umbrel.

## Start a game

1. Install Suroi and allow a few minutes for the native build. The first installation needs internet access and several GB of temporary space for Docker.
2. Open the HTTPS address in Umbrel on port **8975**. Each device must trust the Umbrel certificate and support WebGL. Use landscape orientation on phones.
3. Enter a nickname. With two people, choose **Play Solo** on both devices to compete against one another. The first player can already explore the island while waiting.
4. To play on the same side, choose **Duos** or **Squads** from the selector and click **Create Team**. Share the link and have each teammate click **Ready**. Another team needs to join the same mode for the round to start. Creating a team from Solo defaults to Duos.

There are no bots or public matchmaking servers. Team codes group friends together. They do not restrict access to the game. Anyone who can reach the app can join without an Umbrel account, including via any shared proxy or onion address. Keep the app on a trusted network and avoid port forwarding.

The game keeps preferences and appearances in each browser. Matches and teams live in memory. Stopping, updating or restarting the app ends them.

## Packaging

The package builds the [0.30.5 source revision](https://github.com/HasangerGames/suroi/commit/f16349372e19e80d697f888af8b57e7ef70beb9e) on Linux AMD64 and ARM64. The Dockerfile checks the source archive by SHA-256. Both dependency sets use frozen Bun lockfiles with install scripts disabled. No sample developer accounts are installed.

The upstream Linux spritesheet compiler ships only for x64. The local build packs the original normal-map SVGs with Skia at both resolutions on each CPU. It includes the corresponding sound bank. The game uses the same standard island theme for all three team sizes.

Caddy serves the client and forwards only the lobby, team and match routes over the same origin. Each mode has an isolated Bun process. Its first join creates a game worker. Small groups get a scaled island. The configured limits are two simultaneous matches per mode and 32 players per match. Actual capacity depends on your hardware. No additional host ports, Docker socket or external game service are required.

Suroi is licensed under [GPL-3.0](https://github.com/HasangerGames/suroi/blob/f16349372e19e80d697f888af8b57e7ef70beb9e/LICENSE). The local changes and build instructions are in [hooks/build](hooks/build/).
