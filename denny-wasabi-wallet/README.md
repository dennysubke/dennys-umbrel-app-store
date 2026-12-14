# Wasabi Wallet for Umbrel

A privacy-focused Bitcoin wallet with Tor and coin control

[Wasabi Wallet](https://wasabiwallet.io/) runs on your Umbrel. Open the dashboard tile to use the original Linux desktop interface in a browser. This community package supports AMD64 and ARM64. It works without Bitcoin Node, Lightning, Electrs or a separate Webtop installation.

> [!IMPORTANT]
> A software wallet on your Umbrel is a hot wallet. Recovery words, passphrases and payment details pass through the browser session. Only use devices and a server you trust. Keep the desktop private. Anyone with access to the open session can see or change wallet information. Closing a tab leaves the desktop running.

## First use

1. Install **Wasabi Wallet** from Denny’s Umbrel App Store. The first install builds an image for your CPU. It downloads the signed package and dependencies, which can take several minutes. Later starts reuse the image.
2. Open the tile over HTTPS on port `18277`. Keep Umbrel login enabled. Follow [Umbrel’s certificate instructions](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) on each trusted device. A browser using plain HTTP cannot connect to the desktop stream.
3. Choose **Get Started** to create or recover a wallet. For a first test, use an empty wallet. Follow the backup procedure for the option you select before receiving funds.
4. Allow time for Tor and Bitcoin synchronization. The desktop can be available while the wallet is still catching up. Confirm synchronization inside Wasabi before trusting a balance.

Keep the recovery words or the required recovery shares offline. Keep the wallet passphrase separately and preserve any labels you need. A backup of the app data alone may be insufficient for recovery. See [Wasabi’s recovery guide](https://docs.wasabiwallet.io/using-wasabi/WalletRecovery.html).

To end an active session, close the wallet inside Wasabi and stop the app in Umbrel. Exiting only the desktop program relaunches it. Do not expose this service directly to the public internet.

## Optional Bitcoin Node

For Wasabi to use the Bitcoin Node app on the same Umbrel, install the node, wait for it to sync, then open its connection details for Bitcoin Core RPC. The wallet does not need access to the node’s filesystem.

1. In Wasabi, open **Settings → Bitcoin** and select the same network as the node.
2. For the standard Umbrel Bitcoin Node, enter `http://umbrel-node:8332` under **Bitcoin RPC Endpoint**. This name resolves to the local Docker host from the wallet container. Use the actual RPC port if you changed it. The address above is for the local node connection only.
3. Under **Bitcoin RPC Credential String**, enter the RPC username and password from the Bitcoin Node app in the form `username:password`. Wasabi stores these values in its profile. Keep the screen, files and backups private.
4. Click **Verify connection**, save with **Done**, and restart Wasabi from Umbrel. Check the Bitcoin RPC status in Wasabi.

[Wasabi can use compact block filters](https://docs.wasabiwallet.io/using-wasabi/BitcoinFullNode.html) when the node has built its BIP158 index. Enable block filters in Bitcoin Node if you want to use them and allow time for indexing. Wasabi can fall back to its normal network sources when node services are unavailable. To disconnect, clear both RPC fields and restart.

## What's included

- Wasabi Wallet [2.8.5](https://github.com/WalletWasabi/WalletWasabi/releases/tag/v2.8.5) and its bundled Tor client. Tor is enabled by default. There is no preselected CoinJoin coordinator. Review the [CoinJoin documentation](https://docs.wasabiwallet.io/using-wasabi/CoinJoin.html) before choosing one.
- A dedicated application window using [jlesage/baseimage-gui](https://github.com/jlesage/docker-baseimage-gui). The browser stream requires an HTTPS origin matching the app host and port. The app proxy is the only service connected to both the desktop network and the Umbrel network.
- Wasabi runs under UID and GID 1000. The container has no published host ports, Docker socket or USB devices. Direct VNC, browser terminal, web file manager, automatic host clipboard synchronization, microphone and audio are disabled. Direct hardware wallet access, browser camera forwarding and file transfers are unavailable.
- The package manages software rendering, in-app downloads, the wallet's JSON-RPC server and Tor shutdown at each launch. These settings are reapplied to the wallet configuration files. You can adjust the node, Tor connection and privacy preferences in Wasabi. The optional Bitcoin RPC client is independent from Wasabi’s JSON-RPC server.

## Data, maintenance and tests

The app’s `data` folder is mounted at `/config`. Wallets, settings, labels, logs and network data live under `data/Wasabi`. Stop the app before making an encrypted copy of the complete data folder. Protect backups like the wallet itself. Never post profile files or unredacted logs in a support request.

Use the Umbrel update button and keep the existing installation. Uninstalling an app can remove its data. A failed configuration check stops startup to avoid overwriting incompatible settings. Keep a backup before repairing a damaged configuration.

The [build script](hooks/build/verify.sh) checks the selected Debian package against a pinned SHA-256 digest and verifies its detached signature with [Wasabi’s published signing key](https://docs.wasabiwallet.io/using-wasabi/InstallPackage.html). It also checks the Debian architecture, release version and executable. The download and signature checks happen during the build.

The [native integration tests](../.github/workflows/wasabi-wallet.yml) use disposable umbrelOS hosts. They check a clean standalone installation, authentication, browser streaming, profile persistence, Tor startup and a local regtest node. No real wallet or funds are needed.

[Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream source](https://github.com/WalletWasabi/WalletWasabi) · [Wasabi MIT license](hooks/build/LICENSE.Wasabi)
