# Razzia on Umbrel

A live quiz game for friends, families and teams

## Host your first game

1. Install Razzia from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store) on umbrelOS 2.0 or later. Open the app from the dashboard on the screen everyone will watch. The usual manager address is `https://umbrel.local:8974/manager`.
2. Enter the app password under **Default credentials** in Umbrel. Only the host needs this password. Leave the manager tab open throughout the game.
3. Choose **Around the World** under **Play** and select **Start game**. The six questions include a multiple-choice round and a final estimate. You can edit or delete this starter quiz.
4. Ask players to scan the QR code or open the address shown in the lobby and enter the six-digit PIN. On the default network, the player address is `https://umbrel.local:8974/`. Each player chooses a nickname.
5. When everyone has joined, you can lock the room. Press **Start**, then use **Next** to reveal the standings and advance. After the podium, choose **Exit** and open **Results** to review individual answers.

To write your own questions, open **Quizz** and choose **Create Quizz**. You can add images, audio and video or switch to survey mode for unscored votes. See the [quiz guide](https://github.com/Ralex91/Razzia/blob/4.1.2/docs/quiz.md) for question formats and scoring.

## Access and privacy

Use a trusted local network. Each device needs to reach the Umbrel hostname and trust Umbrel’s local HTTPS certificate. If a phone cannot join, check that it is on the same network and can reach the address on the screen. Guest Wi-Fi may isolate devices.

Players join without signing in to Umbrel. Razzia protects the manager, quiz editor and reports with its own login. Anyone who can reach the app can view the join page and access media by URL. Keep the manager password private, use nicknames and avoid uploading confidential files. Share the player link, never the Umbrel dashboard credentials.

Umbrel forwards the site, API and live WebSocket traffic through one app port. No extra port forwarding is needed. A separate [reverse proxy](https://github.com/Ralex91/Razzia/blob/4.1.2/docs/reverse-proxy.md) must pass WebSocket upgrades on `/ws` and allow space for uploads.

## Storage and updates

The package runs the [upstream image](https://hub.docker.com/r/ralex91/razzia/tags) for AMD64 and ARM64, pinned to the multi-platform digest. Its supervisor prepares the data folder, then runs the web and game services as UID and GID 1000. Umbrel derives a signing key separately from the manager password.

Back up the app before updates. Razzia stores quizzes in `data/config/quizz`, uploads in `data/config/media`, completed results in `data/config/results` and optional [branding](https://github.com/Ralex91/Razzia/blob/4.1.2/docs/branding.md) in `data/config/branding`. Live games run in memory. Finish a round before restarting or updating. The starter quiz ships only on fresh installs.

[Project](https://razzia.app/) · [Source and MIT license](https://github.com/Ralex91/Razzia/blob/4.1.2/LICENSE) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
