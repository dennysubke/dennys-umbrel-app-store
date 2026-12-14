# Bisq for Umbrel

A private peer-to-peer Bitcoin exchange

<p align="center">
  <img src="https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-gallery/main/denny-bisq/logo.png" alt="Bisq logo" width="100">
</p>

Bisq is a decentralized peer-to-peer exchange for buying and selling Bitcoin directly with other people. This Umbrel package runs the complete Bisq 1 desktop application continuously on your server and makes the original graphical interface available through your browser.

> [!WARNING]
> **This app supports only `amd64` / `x86_64` systems.** It is not compatible with Raspberry Pi devices or other `arm64` hardware. It is intended for Umbrel Home and other x86-64 Umbrel installations.

> [!IMPORTANT]
> Bisq is a resource-intensive desktop application. The graphical interface, Java runtime, Bitcoin network synchronization, and Tor services run continuously inside the container. Systems with limited available memory may become slow or unresponsive while Bisq is running.


## Features

- Complete Bisq 1 desktop interface in the browser
- Direct peer-to-peer Bitcoin trading
- Integrated Tor connectivity
- Local wallet and trade data storage
- Persistent operation while your computer is turned off
- Umbrel login and HTTPS access through the dashboard
- No directly exposed VNC port
- Optional connection to your own Bitcoin node
- Cryptographic verification of the official Bisq installation package
- Persistent Bisq configuration across app updates

## Architecture support

| Platform | Supported |
|---|---:|
| Umbrel Home | Yes |
| x86-64 mini PC or server | Yes |
| `amd64` / `x86_64` | Yes |
| Raspberry Pi 4 or 5 | No |
| `arm64` / `aarch64` | No |

The Docker image is intentionally built only for `linux/amd64` because the official Bisq 1 Linux release is provided for x86-64 systems.

Installation on ARM64 hardware is not supported. This includes Raspberry Pi devices, even when running a 64-bit operating system.

## Starting Bisq

Use the app tile in Umbrel on port `8399`. Sign in to Umbrel if prompted. On umbrelOS 2, use the HTTPS address shown in the dashboard and trust the local Umbrel certificate on your device. Keep this desktop on a trusted network. Anyone with access to the open session can interact with your wallet.

Allow at least 8 GB of system RAM, four CPU cores and enough disk space for the desktop, trading data and backups. An SSD helps when Bisq reads large data files.

- **Installation and updates** build the desktop image locally. The build downloads the official AMD64 package, checks the SHA-256 digests of the package and signature, and verifies the OpenPGP signature against the pinned Bisq signing fingerprint. It needs access to Docker Hub, Debian mirrors, GitHub releases and bisq.network.
- **Opening the desktop** uses a Java class archive created once in an offline build stage with an empty profile. Java can fall back to normal class loading if necessary. The 1280 × 800 display and cached, versioned web assets reduce the data your browser has to load.
- **Connecting to the network** is separate. Read the terms in Bisq on first use. Tor, Bitcoin and DAO synchronization can still take several minutes. Leave the app running. Closing a tab only disconnects the viewer, so reopening the app returns to the running session.
- **Restarting** normally reuses the built image. Clearing the Docker build cache can cause a new build. Avoid repeated restarts during synchronization.

A green container health check means the desktop process and web server are running. Check network and wallet status inside Bisq before trading.

## Before funding the wallet

1. Set a strong Bisq wallet password.
2. Write down the wallet seed and store it offline.
3. Create a Bisq application backup.
4. Verify that the backup can be accessed.
5. Keep only the amount required for active trades in the Bisq wallet.

## Updating to Bisq 1.10.13

[Bisq 1.10.13](https://github.com/bisq-network/bisq/releases/tag/v1.10.13) is required for trading, BSQ and the DAO. It includes an updated Tor release and newer DAO and peer data.

1. Review pending trades. Confirm you have your recovery seed and make a backup from inside Bisq.
2. Stop the app cleanly in Umbrel and back up the entire persistent data folder to a secure location. The seed alone cannot restore payment accounts, open trades or your trading identity.
3. Select **Update** for **Bisq** in the community store. Do not uninstall the app. Keep the existing installation and allow time for the first build.
4. Open Bisq from the dashboard. The previous package disabled the Umbrel login check. This version enables it. Verify the app version and existing accounts, then allow network synchronization to finish.

If an update fails, preserve the original data and backup. Avoid downgrading an opened profile, deleting lock files or running two copies with the same identity. For support, report the app version and the stage at which startup stopped. Never attach wallet files, account data or unredacted logs.

## Persistent data

The app still mounts `${APP_DATA_DIR}/data` at `/config` and runs Bisq as UID/GID 1000. The profile remains at

```text
${APP_DATA_DIR}/data/Bisq
```

The profile includes the following data.

- Wallet data
- Wallet seed information
- Payment accounts
- Open and completed trades
- Dispute information
- Bisq settings
- Tor and network data
- Local databases
- Application backups

These files contain sensitive financial information and must never be added to the Git repository, shared publicly, or included in support logs without careful review.

Updating the Docker image does not normally remove this directory.

## Connect your Umbrel Bitcoin node

Bisq can optionally connect to the Bitcoin node running on the same Umbrel device.

1. Open the **Bitcoin Node** app on Umbrel.
2. Open its connection details.
3. Copy the Bitcoin P2P Tor address including port `8333`.
4. Open Bisq.
5. Go to **Settings → Network Info**.
6. Enable **Use custom Bitcoin Core nodes**.
7. Enter the onion address and P2P port together.

```text
exampleaddress.onion:8333
```

8. Keep Tor enabled for the Bitcoin network.
9. Restart Bisq when prompted.

The connection may take several minutes to become available after restarting.

## Security notice

Bisq includes a hot wallet and manages sensitive trading information locally.

- Back up the wallet seed and application data before funding the wallet.
- Store the seed independently from the Umbrel device.
- Protect access to the Umbrel dashboard.
- Verify payment details before sending money.
- Review trade information before confirming transactions.
- Install security updates promptly.
- Avoid keeping unnecessary Bitcoin balances in the Bisq wallet.
- Never share wallet files, seeds, passwords, or complete diagnostic archives.

Bisq is non-custodial, but the security of the local wallet and Umbrel server remains the responsibility of the user.
