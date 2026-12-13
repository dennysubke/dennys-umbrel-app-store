# Satscape

An interactive Bitcoin mempool explorer with ten pixel worlds.

## Getting started

Install **Bitcoin Node** and **Satscape** from the app store. Open Satscape from the dashboard. The app proxy handles sign-in on port **8962**. There is no separate password. A pruned Bitcoin Node is supported. A wallet, a transaction index and an additional blockchain download are unnecessary.

Wait for the node to finish syncing or choose **Simulation** to explore immediately. The first visit uses German on German-language devices and English elsewhere. You can change the language in Settings.

## Exploring a transaction

1. Select a character or search for a full Bitcoin transaction ID. The local search checks your mempool and the six most recent available blocks.
2. Switch worlds to follow the same transaction. Open the tracking panel to see its fee, fee rate and virtual size while it is pending.
3. Choose **Latest block**, select a block and visit its planet in BlockSpace. The block hash determines what the planet looks like.

| World | What to look for |
| --- | --- |
| Satlantis | Fish of different sizes and a treasure rising from the reef |
| Satoshi Speedway | Race cars with speeds tied to fee rates |
| Proof of Pizza | Orders moving through a pizzeria |
| BlockSpace | Robots loading a rocket for its next launch |
| Blockstadion | Fans cheering in the stands |
| Satoshi Industries | Parcels moving through a factory |
| BlockForest | Flowers growing in a forest |
| Sat Night Fever | A dance floor that responds to the mempool |
| BlockKingdom | Knights on their way to the castle |
| Satoshi City | Traffic flowing through the city |

Use **Auto tour** to cycle through the worlds. The playback controls let you pause the scene, turn on sound and enter full screen.

## Data and privacy

- **Local node** is the default. The server reads Bitcoin Core via RPC and uses ZMQ sequence notifications when available. It polls when notifications are unavailable. RPC credentials stay on the server. No data goes to a public explorer in this mode.
- **Simulation** generates fictional transactions in the browser. The button for simulating a block is available only here. It cannot change your node.
- **Public** is an explicit choice for the current session. Your browser contacts [Blockstream](https://blockstream.info/) directly. Blockstream can see your IP address. Transaction searches in this mode filter the local sample.
- The **dashboard widget** always shows the local node's pending count, mempool size, block height and latest block transaction count. It shows dashes when local data is unavailable.

Switching sources clears tracking. A disconnected node never silently switches to simulation. Busy scenes use a sample of transactions. Local mempool totals come directly from the node, while the median fee rate reflects the sample. The animations do not predict inclusion in a particular block.

## Package details

The Node.js service runs as UID 1000 with a read-only filesystem and no additional packages. The app includes the art, sprites, sound synthesis, fonts and [font licenses](assets/fonts). Preferences are saved in the browser. There is no application database to back up.

The installer renders the templates and mounts the resulting files read-only. The Compose file uses a pinned multi-platform image for Linux AMD64 and ARM64. It publishes no direct container ports.

For development, run `bash .github/tests/satscape/check.sh` from the repository root with Node.js 24. The [installation workflow](../.github/workflows/satscape.yml) also installs the package on disposable hosts, exercises a pruned Bitcoin regtest chain through the authenticated proxy and verifies a restart.
