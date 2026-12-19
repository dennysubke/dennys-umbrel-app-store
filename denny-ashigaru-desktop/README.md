# Ashigaru Desktop for Umbrel

[Ashigaru Desktop 2.0.1](https://github.com/linkinparkrulz/ashigaru-desktop/releases/tag/v2.0.1) runs on your Umbrel. Your browser displays the original Linux desktop over a remote session. This community package is independent of [Ashigaru Terminal](../denny-ashigaru) and does not use or migrate its data.

> [!WARNING]
> Everyone with access to this app shares **one desktop**. Closing a tab or leaving the Umbrel dashboard does not lock a wallet. A person with access to the session can operate open wallets. The Umbrel host processes anything you enter, including passwords and recovery words. Keep signing keys on a separate device and start with a watch-only wallet. Never enter a hardware wallet's recovery words here.

## First use

1. Install **Ashigaru Desktop** from Denny’s Umbrel App Store on AMD64 or ARM64. Allow several minutes for the first installation. Umbrel builds a local image, downloads the Linux release and verifies it before extraction.
2. Follow [Umbrel’s HTTPS setup](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) on a trusted device. Open the dashboard tile on HTTPS port `18504`. Keep Umbrel authentication enabled. Keep the desktop off the public internet and avoid sharing it. The app uses your Umbrel login. Each wallet has its own protection.
3. Start offline. Use **Tools → Guided Tour** for a walkthrough. Under **New / Restore… → Watch-only**, import an extended public key or public output descriptor to monitor a wallet without its signing keys. Treat this information as private. It can reveal the wallet’s transaction history.
4. Choose a server as described below. Wait for synchronization before relying on balances or deposit details. The desktop supports receiving, account management and Whirlpool. Use a compatible mobile wallet for ordinary outgoing payments.
5. Close the wallet before leaving the desktop. To end the session, stop the app in Umbrel. Closing the application window relaunches Ashigaru. Avoid stopping or updating during an active operation.

## Server choices

The first launch selects no remote server. To start the bundled Tor client, open the connection menu at the top right and choose **Go online**. This choice persists across restarts. Allow time for Tor to connect.

- **Your own Electrs on this Umbrel** — Let Bitcoin Node sync and Electrs finish indexing. In **Settings → Server**, select **Private Electrum**, set the host to `umbrel-node`, port to `50001` and SSL off for this local connection. Use **Test Connection**. The host name is a Docker host alias inside this app. Local Electrs traffic goes directly to your Umbrel. The browser still uses HTTPS.
- **Another server** — Configure your own Electrum endpoint under **Settings → Server**, or open the server menu and choose **Browse Dojo Bay…** after Tor connects. A remote server can associate the wallet addresses you query. Tor does not hide these queries from that server.

No other Umbrel app is required. The initial settings disable automatic wallet reopening, transaction notifications, exchange rates, update checks and experimental swaps. Fee estimates come from the selected server. Use Umbrel for updates. The in-app installer cannot replace the packaged application.

## Data and recovery

Back up recovery words and any additional passphrase separately, offline. Verify your recovery plan before receiving funds. Stop the app before copying its entire private `data/` directory. Protect backups with encryption. Wallets, preferences and swap state live under `data/Ashigaru/`. Uninstalling can delete them. To restore, stop the app and restore the whole directory with its original ownership and permissions. If a configuration file is unreadable, restore a known-good backup before restarting.

If you enable the experimental swap engine, read the [upstream recovery notes](https://github.com/linkinparkrulz/ashigaru-desktop/blob/v2.0.1/docs/FEATURES.md#swaps-badbank-coin-to-monero) first. Unfinished swaps can depend on keys in `swaps/` for a refund. Wallet words alone do not replace that folder. Keep the app running and check recovery status before any maintenance. Never share wallet files, logs containing private details, passphrases or pairing codes in support requests.

## Package and verification

- The [build](hooks/build/Dockerfile) uses a digest-pinned [Debian GUI base](https://github.com/jlesage/docker-baseimage-gui). [Release verification](hooks/build/verify.py) checks the maintainer’s Bitcoin message signature against the [published signing address](https://github.com/linkinparkrulz/ashigaru-desktop/blob/v2.0.1/docs/ReleaseFormat.md), the source commit, version, signed checksum list and pinned architecture-specific SHA-256. The AppImage is unpacked without FUSE. Only the application and its icon are copied from the build stage.
- The desktop runs as UID and GID 1000 on its own Docker network. Only the Umbrel proxy joins both networks. The stream checks the HTTPS origin. No additional host ports, Docker socket, USB devices or camera are mounted. Direct VNC, the browser terminal, file manager, microphone, audio and automatic host clipboard synchronization are disabled.
- The [integration tests](../.github/workflows/ashigaru-desktop.yml) use disposable Umbrel hosts and test data. They do not create or unlock wallets, move funds, or perform CoinJoins or swaps.

[Upstream source and GPLv3 license](https://github.com/linkinparkrulz/ashigaru-desktop/tree/v2.0.1) · [Feature guide](https://github.com/linkinparkrulz/ashigaru-desktop/blob/v2.0.1/docs/FEATURES.md) · [Report a package problem](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
