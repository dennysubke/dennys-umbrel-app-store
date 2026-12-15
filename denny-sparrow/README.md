# Sparrow Wallet for Umbrel

A Bitcoin wallet with coin control and multisig

This community app runs the original [Sparrow desktop](https://sparrowwallet.com/) on your Umbrel. Your browser displays the desktop over HTTPS. AMD64 and ARM64 are supported. You can install it without Bitcoin Node or Electrs.

> [!IMPORTANT]
> Everyone who opens this app shares one desktop. Closing a tab leaves it running. An unlocked wallet stays accessible until you lock or close it. A private key entered here is available to software running on the host. Prefer a watch-only wallet and keep signing keys on a separate device. Do not enter a hardware wallet's recovery words into this session.

## First use

1. Install **Sparrow Wallet** from Denny’s Umbrel App Store. Allow several minutes to download and verify the Linux release and build the local image. Subsequent starts reuse it.
2. Open the dashboard tile over HTTPS on port `18287`. Follow [Umbrel’s certificate instructions](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) on each trusted device. Keep Umbrel login enabled. Avoid public exposure, shared computers and untrusted browser extensions.
3. Sparrow starts **offline**. Choose a server as described below, or stay offline to inspect a transaction. The connection switch is in the lower right. Wait for synchronization before relying on any balance.
4. Open **File → New Wallet** or **File → Import Wallet**. A watch-only wallet can use a public descriptor or an extended public key. An extended public key reveals sensitive financial information. Keep it private.
5. Lock or close the wallet when done. To end the desktop session, stop the app in Umbrel. Exiting Sparrow alone relaunches the program.

## Choose a server

- **Electrs on the same Umbrel** — Let Bitcoin Node sync and Electrs finish indexing. In **File → Settings → Server**, select **Private Electrum**. The first launch already sets the host to `umbrel-node`, port `50001`, and SSL off for this local connection. Click **Test Connection**, then close settings and switch online. The hostname points to the Docker host. It is local to this package. The browser still uses HTTPS.
- **Other servers** — Choose your own Electrum server or Bitcoin Core in the same settings. Use the actual endpoint and transport required by your server. For the standard Bitcoin Node on this Umbrel, use host `umbrel-node`, port `8332` and the RPC user and password shown by Bitcoin Node. Use credentials for RPC access only. Sparrow stores server settings on disk. A public Electrum server can associate wallet addresses with each other.

The initial preferences use the selected server for fee estimates and disable automatic wallet reopening, fiat rate requests, notifications and in-app release checks. Subsequent changes, including online mode, are saved. Use Umbrel to update the app.

## Signing and backups

The remote desktop has no direct USB access, webcam forwarding, browser file manager or automatic host clipboard synchronization. For a PSBT, use Sparrow's text export or copy function and the desktop's manual clipboard panel. Use **File → Open Transaction → From Text** to read the signed transaction. Check recipients, amounts, fees and change on the signing device. Never copy recovery words or private keys through the clipboard.

Keep recovery information offline. For multisig, also preserve the wallet policy, descriptors and cosigner details. A backup of the app folder alone may be insufficient. Store an encrypted copy of the complete `data` folder while the app is stopped. Wallets and preferences normally live in `data/Sparrow`. Protect logs and backups. Removing the app can remove this data. If the settings file cannot be read, stop the app and restore a known-good `data/Sparrow/config` from backup.

Read the [Sparrow quick start](https://sparrowwallet.com/docs/quick-start.html) and [security guidance](https://sparrowwallet.com/docs/best-practices.html) before using a wallet with funds.

## Package details

[The build](hooks/build/verify.sh) verifies the [2.5.7 release](https://github.com/sparrowwallet/sparrow/releases/tag/2.5.7) against Craig Raw’s signed manifest, the pinned signing fingerprint and a separate SHA-256 digest per architecture. The public key comes from [Craig Raw on Keybase](https://keybase.io/craigraw/pgp_keys.asc). Compare the fingerprint with [Sparrow’s verification guide](https://sparrowwallet.com/download/). The verified Debian package includes the upstream Apache 2.0 license in `/opt/sparrowwallet/share/doc/copyright`.

The [desktop image](https://github.com/jlesage/docker-baseimage-gui) runs Sparrow under UID and GID 1000 with software rendering. Only the authenticated Umbrel proxy joins both app networks. No desktop ports, Docker socket or USB devices are exposed to the host. The desktop stream checks the HTTPS origin. Direct VNC, terminal, microphone, audio and web file manager access are disabled.

The [integration workflow](../.github/workflows/sparrow.yml) installs the app on disposable umbrelOS hosts. It checks login, the streamed desktop, offline startup, settings persistence and a local Electrum protocol handshake. It uses no wallet or funds.

[Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream source](https://github.com/sparrowwallet/sparrow)
