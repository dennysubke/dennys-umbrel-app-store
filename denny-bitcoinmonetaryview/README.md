# Monetary View for Umbrel

[Monetary View 0.3.15](https://github.com/MarkSierra/BitcoinMonetaryView/releases/tag/v0.3.15) analyses your own blocks using the [Monetary Node rules](https://github.com/MarkSierra/BitcoinMonetaryView/blob/v0.3.15/NOTICE). Its storage comparison is a projection. Installing this dashboard leaves your node software, block files and validation rules unchanged.

## Getting started

1. Install **Bitcoin Node** or **Bitcoin Knots** and let it sync. A wallet, Electrs and a transaction index are unnecessary.
2. Install **Monetary View** from Denny’s Umbrel store. Open it from your home screen on port **8348**. Keep the Umbrel login enabled. There is no separate app password.
3. Start with **Overview**. The first pass covers the most recent 1,000 blocks. A sample of older blocks produces a provisional estimate marked with ≈. The full scan replaces it with measured results. **Blocks** lets you inspect a height or hash. **History** compares dates and block ranges. **UTXO set** shows the age and type of flagged unspent outputs.

Use **Connection** to check your node or change the scan schedule, time zone and speed. Eco is the default. The [upstream estimates](https://github.com/MarkSierra/BitcoinMonetaryView/tree/v0.3.15#how-long-does-the-full-scan-take) for an SSD on Umbrel-class hardware are 2–4 days in Eco mode or 12–24 hours at full speed. Allow about 4–8 GB for the mainnet database plus room for the filter and future growth. The scan resumes after a restart.

On a **pruned node**, the scanner can read only retained blocks. The full historical series and exact UTXO counts require every block from genesis. Turning pruning off does not restore blocks that were already deleted.

## Data and access

The [upstream image](https://github.com/MarkSierra/BitcoinMonetaryView/pkgs/container/bitcoinmonetaryview) runs on AMD64 and ARM64. Umbrel supplies the Bitcoin RPC connection and protects the dashboard and API. The only application bind mount is its own data directory. The app uses read-only methods and can also read raw blocks via the node's REST interface when enabled. Once a week it requests UTXO statistics. Bitcoin Core may flush its in-memory UTXO cache to disk to answer, which can increase disk and CPU usage briefly.

Settings live in `data/app/settings.json`. Umbrel backups skip the per-network scan databases and filters. After a restore, the app rebuilds results from available blocks. Keep a separate export if you plan to prune the node. Moving the app's data to another drive is supported on umbrelOS 2.0.

## Verification and credits

The [integration test](../.github/workflows/bitcoinmonetaryview.yml) uses disposable umbrelOS instances and a local Bitcoin regtest chain. It checks login, block classification, CSV export, saved settings and catch-up after restart. Regtest does not measure mainnet performance.

[Mark Sierra and contributors](https://github.com/MarkSierra/BitcoinMonetaryView) publish Monetary View under [AGPL-3.0-or-later](https://github.com/MarkSierra/BitcoinMonetaryView/blob/v0.3.15/LICENSE). This package follows their [Umbrel integration](https://github.com/MarkSierra/BitcoinMonetaryView/blob/v0.3.15/docs/umbrel.md) with its own app ID, port and data folder. The gallery shows the released dashboard with the project's synthetic demo chain. Monetary View is independent of the Monetary Node project.
