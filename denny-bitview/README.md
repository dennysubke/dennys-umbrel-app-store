# Bitview for Umbrel

[Bitview 0.14.0](https://github.com/bitcoinresearchkit/mono/tree/v0.14.0) is the self-hosted application built on the Bitcoin Research Kit. It indexes Bitcoin Node on the same Umbrel and serves the original website, Studio, block explorer, mempool, mining tools, REST API and MCP endpoint. Electrs and mempool are optional, independent apps.

## Before installing

- Run **Bitcoin Node** with **pruning disabled**. The first index requires every block since genesis. If your node has already pruned blocks, restore the complete chain in Bitcoin Node first. Bitview never changes the node's settings.
- Allow approximately **290 GiB of extra SSD space** on the Bitview volume for mainnet, plus room for growth. The first sync can take hours. The [upstream guide](https://github.com/bitcoinresearchkit/mono/blob/v0.14.0/crates/bitviewd/README.md) recommends **16 GB of RAM**. The package supports AMD64 and ARM64. Low-memory devices may struggle even with a smaller cache.
- Launch the app from Umbrel over HTTPS on port **3110**. Trust your Umbrel LAN certificate. Use your Umbrel login. There is no separate Bitview account.

## Using Bitview

The startup page waits for Bitcoin Node to finish syncing, checks for pruning and free space, and follows the last block reported by the indexer. A first mainnet index waits for at least 290 GiB free. Bitview also requests a clean shutdown if free space falls below 5 GiB and retries when space is available. Leave room for pending writes. Processing can continue after every block has been read. The page opens the website automatically when the local API is ready.

- **Explorer** searches for blocks, addresses and transactions and shows the current mempool.
- **Studio** charts series, presets and formulas. **Globe** groups blocks by the mining pools' home countries, which may differ from the physical location of individual miners.
- **API** is at `/api`, with `/openapi.json` for the schema. `/health` describes the running index. `/_umbrel/status` shows local startup status. API and MCP clients need access through an authenticated Umbrel session. Keep this instance private. Upstream also supports broadcasting pre-signed transactions.
- The **dashboard widget** shows status, indexed block height, mempool size and the number of distinct data series. A dash indicates a value that is still unavailable.

## Storage and maintenance

The package mounts only the selected network's block folder, read-only. RPC credentials from Umbrel are passed to the daemon as a private in-memory cookie. The core server listens on loopback. The Umbrel gateway forwards requests through the app's local startup service. Bitview uses no external blockchain API as a fallback.

First launch fetches the architecture-specific [community build](https://github.com/dennysubke/bitview-umbrel/releases/tag/bitview-v0.14.0-1). The launcher checks its pinned SHA-256 digest before every extraction. Later starts reuse the compressed file in `data/cache`. The [build workflow](https://github.com/dennysubke/bitview-umbrel/blob/ae7230edd0a52999a7fc642e8662d4976c13f2d3/.github/workflows/bitview-build.yml) uses the upstream v0.14.0 commit, locked dependencies and portable CPU settings. The MIT license is included.

Indexes are separated by network under `data/index`. Restart Bitview after changing Bitcoin Node's network or storage. When a block folder was missing at installation, restart after Bitcoin Node has created it. The shared vector cache defaults to 1024 MiB and can be changed in Umbrel app settings. Other components also use memory. During initial sync a clean stop can take many minutes. Avoid interrupting it.

The large index and download cache are excluded from automatic Umbrel backups. A restore rebuilds them. The historical mempool observations, block audits and logs inside the index cannot all be recovered from the blockchain. To preserve them, stop the app and back up the data folder with a sparse-file-aware tool. Use disk usage to measure the allocated space of sparse files.

## Verification

The [integration test](../.github/workflows/bitview.yml) installs the official node on a local regtest network and exercises the packaged service on native x86-64 and ARM64 runners. It checks the block hash against Bitcoin Core and checks again after a restart. Regtest does not measure mainnet storage, sync duration or memory use.
