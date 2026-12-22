# LANCommander on Umbrel

LANCommander serves your PC game library from Umbrel. Use the web dashboard to prepare games and manage players. Each player installs the [matching desktop launcher](https://github.com/LANCommander/LANCommander/releases/tag/v2.2.2) on their own computer. This package contains the server only.

## Set up the library

1. Open LANCommander in Umbrel and keep **Require Umbrel login** enabled. Choose **Connect** with the preselected SQLite database, keep the default paths and select **Next**.
2. Select **Skip** to continue without an online metadata provider, or configure one if you want to look up game details. Create an administrator with a unique password and sign in. There are no shared default credentials.
3. Add a regular account for each player. Public registration is disabled on a fresh install.
4. In **Games**, add a title, upload a ZIP archive and configure the launch action for its executable. Publish the version when it is ready. Test the installation on one computer before inviting the other players.

Only distribute files you are allowed to share. Review any installation and launch scripts carefully. They can run commands on the player's computer. Use trusted games and accounts on a private LAN.

## Connect a player

Trust the Umbrel local HTTPS certificate on the player's machine. Enter **https://umbrel.local:28400** in LANCommander Launcher 2.2.2, replacing `umbrel.local` with the Umbrel hostname shown in your browser. Omit the path after the port. Sign in with the player's LANCommander account. A player does not need your Umbrel password.

The server uses the same HTTPS port for the web dashboard and the launcher. Discovery broadcasts and the legacy IPX relay are disabled. The base image supports AMD64 and ARM64. The package does not configure Wine, SteamCMD, host Docker management or ports for dedicated game servers. The launcher runs games locally on the player's computer.

## Access and storage

- Umbrel protects the setup wizard, web login, dashboard, Blazor connection and registration. The launcher can probe the root with a HEAD request. Ordinary visits there redirect to the dashboard.
- The launcher uses LANCommander credentials on selected API routes. The gateway checks the session with LANCommander before serving game archives or connecting the launcher hubs. Login, client settings and linked artwork are reachable without an Umbrel session. Keep the service on a trusted network and avoid public port forwarding.
- The server runs as UID and GID 1000. The first start writes `Settings.yml` once with a random signing secret. Later starts keep your settings. Update the server through Umbrel.
- Keep the default paths beneath `/app/Data`. This is the app's `data/server` directory and moves with Umbrel app storage. It includes SQLite, settings, signing keys, uploads, media and player saves. Stop the app before copying this whole directory for backup. Protect the copy and restore it as a unit.
- Allow enough space for archives and uploads. The service streams requests and downloads through its gateway. Online metadata is optional and may send game titles to a provider.

[Project documentation](https://lancommander.app/GettingStarted/) · [Release notes](https://lancommander.app/Releases/2.2.2/) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
