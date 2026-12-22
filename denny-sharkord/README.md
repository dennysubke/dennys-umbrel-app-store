# Sharkord on Umbrel

[Sharkord 0.0.35](https://github.com/Sharkord/sharkord/releases/tag/v0.0.35) hosts text channels, direct messages, group calls and screen sharing on your Umbrel. This Community Store package uses the upstream multi-architecture image for AMD64 and ARM64. Sharkord is in alpha. Back up your server before updating.

## Start a group

1. Install Sharkord on umbrelOS 2.0 or newer. Trust Umbrel’s local HTTPS certificate on each device, then open the app from the dashboard. The usual address is [https://umbrel.local:4991](https://umbrel.local:4991).
2. Enter **admin** as your identity and copy the password from **Default credentials** in Umbrel. Choose **Connect**. The account already owns this server. Set your display name and avatar under **User Settings → Profile**.
3. Open **User Settings → Password** to change the password. Generate and save a recovery code after changing it. The original password shown in Umbrel stays the same even after you change it in Sharkord.
4. Open the menu beside the server name and choose **Server Settings**. Set a name and description. Under **Invites**, create a link with an expiry and a limit on uses. Share it privately. Each invitee chooses a separate identity and password.
5. Select **General Text** to write your first message. For calls, select **General Voice** and allow microphone access. Use the camera and screen buttons as needed.

Sharkord handles member authentication directly so that invited guests can use the app without an Umbrel account. The sign-in page is visible to anyone who can reach the app. Registration starts in invite-only mode. Leave it that way for a private group.

## Network and calls

| Port | Purpose |
| --- | --- |
| 4991 TCP | Umbrel’s HTTPS gateway for the web app, API and WebSocket connections |
| 14991 UDP and TCP | Direct WebRTC traffic for voice, video and screen sharing |

The package advertises the host’s LAN IPv4 address. Restart Sharkord if that address changes. For a device with multiple interfaces, choose the address reachable by your group under **SHARKORD_WEBRTC_ANNOUNCED_ADDRESS** in Umbrel’s app settings. The package uses 14991 for media in place of the upstream default of 40000, which falls in Umbrel’s virtual machine range.

Remote calls need a route to the media port in addition to the HTTPS connection. A private VPN that can reach the LAN is one option. For a public deployment, set up trusted HTTPS with WebSocket support, configure a directly reachable IPv4 address or DNS name in **SHARKORD_WEBRTC_ANNOUNCED_ADDRESS**, and route both protocols on port 14991 to Umbrel. If local callers also need a separate address, set **SHARKORD_WEBRTC_INTERNAL_ANNOUNCED_ADDRESS** to the LAN IPv4 address. Both addresses are shared with callers. An HTTP tunnel alone cannot carry call media. See the [network settings](https://sharkord.com/docs/configuration) and [HTTPS guide](https://sharkord.com/docs/https/why).

## Data and recovery

- The isolated setup container starts Sharkord on loopback, registers the owner using the per-install Umbrel password and applies the [owner token](https://sharkord.com/docs/introduction/owner-permissions) through Sharkord’s own API. It also requires invitations and enables signed file URLs. This runs only on a fresh install.
- The master token is stored in `data/recovery/owner-token` with mode 0600. It can grant ownership to any existing account. Keep it private, including in backups. The running chat server has no mount for this file and receives no initial password. Never paste the token in a message, screenshot or issue.
- The server keeps its SQLite database, configuration, uploads, plugins and other state in `data/sharkord/server`. Messages are readable by the server. Use trusted storage that supports Linux permissions and running the included media worker. Install only trusted plugins because they run with server privileges.
- Stop the app before a manual backup. Copy the entire `data` folder, including any SQLite WAL files and the recovery folder. Restore it together with ownership 1000:1000. Starting the app again preserves the accounts, changed passwords and registration settings.
- Sharkord 0.0.35 normally queries IPinfo for sign-in locations. This package blocks that lookup to keep member IP addresses private. In this version the login history depends on successful lookups, so past logins and shared-IP reports may be incomplete. The optional welcome dialog is off to avoid repeated prompts. Members can edit their own profiles at any time. The app can still make external requests for features such as link previews.
- The server runs without host networking, added capabilities or Docker socket access.

## Credits

[Sharkord and its icon](https://github.com/Sharkord/sharkord/tree/v0.0.35/apps/client/public) © 2025 Sharkord Team, distributed under the [MIT license](LICENSE). The store icon uses the upstream shark on a full square background. Gallery screenshots show the released web interface with fictional group data.
