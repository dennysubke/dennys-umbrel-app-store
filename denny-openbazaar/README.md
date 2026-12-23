# OpenBazaar on Umbrel

Keep a peer-to-peer store running on your Umbrel. OpenBazaar serves its own product catalog, listing editor and device controls through the dashboard. Closing your browser leaves the node running.

**This is an alpha for test coins only.** Use the built-in demo products to try the shop. Never send real funds, import a recovery phrase from another wallet or use real customer details. Bitcoin uses testnet4, Monero uses stagenet and Lightning uses Mutinynet signet. These networks are separate.

## First launch

1. Install the local Umbrel certificate authority on the device you will use. Keep **Require Umbrel login** on and open the dashboard link in a passkey-capable browser. The usual address is https://umbrel.local:8790. Use the actual Umbrel hostname and port, including any mDNS suffix. An IP address or another domain will not work.
2. Select **Sign in** in the top bar, then **Create a passkey**. The first passkey claims the node. Do this before sharing access. The initial public view can show an empty catalog and a Tor Browser notice. Signing in loads the catalog from your node.
3. Choose a separate wallet passphrase. Write down the backup words privately and confirm the requested words. A passkey signs you in. The wallet passphrase is still required to spend test coins.
4. Choose **Start shopping** for the test catalog or **Set up my store** to sell. You can also choose **Settings → Start selling** later. Anything you publish, including your public profile and photos, may be visible to others. Use a country or state for your region.

## Devices and access

Open **Settings → Home node → Pair a new device**. In the [OpenBazaar client](https://github.com/OpenBazaar/openbazaar-rs/releases/tag/v0.1.0-alpha.25), select **Connect to my home node** and scan the code or enter the eight words. Only approve a request if the four emoji match. Leave time for the Tor connection to start. Add a second passkey or pair a backup device before changing the hostname or replacing your browser.

From the OpenBazaar app terminal in Umbrel you can also list devices or start pairing with a native client. Keep the terminal and pairing words private.

```sh
ob-node devices --data-dir /data
ob-node pair --data-dir /data
```

## Storage and networking

- Back up the entire app data directory and preserve the original Umbrel device seed. The seed derives a stable vault passphrase for this app. The separate wallet recovery words do not restore your listings, orders or device list. Stop the app before a manual file copy.
- The package runs the upstream AMD64/ARM64 image as UID 1000 on a dedicated Docker network. It keeps persistent data in `data/node`, mounted at `/data`. The root filesystem is read-only and the container has no extra capabilities.
- Umbrel handles HTTPS and access control. The node serves the full web client through `--web-listen` and checks the exact HTTPS origin. Its local API stays on loopback. No container ports are published directly.
- OpenBazaar runs Tor internally for its marketplace and paired devices. The store uses a separate public onion service. The Umbrel login protects the local dashboard, not listings you publish on the network. No router changes or additional Umbrel apps are needed.

[Upstream project](https://github.com/OpenBazaar/openbazaar-rs) · [Home node guide](https://github.com/OpenBazaar/openbazaar-rs/blob/v0.1.0-alpha.25/docs/home-node.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The app icon is the [original OpenBazaar launcher artwork](https://github.com/OpenBazaar/openbazaar-rs/blob/v0.1.0-alpha.25/apps/mobile/public/brand/ob-market-logo-256.png). The gallery uses the bundled test catalog and a local sample store. See [LICENSE](LICENSE).
