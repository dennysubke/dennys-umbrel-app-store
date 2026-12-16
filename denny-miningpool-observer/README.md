# Miningpool Observer for Umbrel

Compare transactions in your Bitcoin node’s block templates with the ones mining pools actually include. [0xB10C’s miningpool-observer](https://github.com/0xB10C/miningpool-observer) runs on your Umbrel. Your own observations populate the dashboard.

## First comparison

1. Install **Bitcoin Node** or **Bitcoin Knots**, select **mainnet** and let the node synchronize. A pruned node can compare new blocks. No wallet, transaction index, Electrs or separate mempool app is needed.
2. Install **Miningpool Observer** from Denny’s community store. Open it from the Umbrel home screen on port **8349**. The app uses your Umbrel login. When the node is still syncing, the waiting page refreshes automatically.
3. Choose **Templates & Blocks** after the next block arrives. Open a row to compare fees, transaction counts and fee-rate distributions. Use **Filter by Pool** to focus on one pool.

The observer asks for a template about every ten seconds. It needs a template from before a block appeared. Installation, restarts or downtime can therefore leave gaps. There is no historical backfill.

**Missing Transactions** shows transactions absent from at least three eligible blocks. **Conflicting Transactions** shows competing spends of the same output. Differences in propagation, timing, fee policy and private submissions can all affect a comparison. A missing transaction by itself cannot establish intentional filtering.

## Operation and privacy

- The observer gets the selected node’s RPC endpoint and credentials from Umbrel. It does not mount Bitcoin data directories. Only the observer receives RPC credentials. The app never asks for wallet keys.
- The web server uses a separate PostgreSQL role with SELECT privileges. Only the Umbrel proxy connects it to the browser. The database is on an internal network. Monitoring listens on the observer’s loopback interface.
- The observer downloads the [pool list](https://github.com/bitcoin-data/mining-pools) and [Bitcoin address list](https://github.com/0xB10C/ofac-sanctioned-digital-currency-addresses) from GitHub at startup and updates them daily. The first start needs access to raw.githubusercontent.com. Opening a third-party explorer link sends the selected hash or address to that site.
- The mainnet address check scans the UTXO set about every three hours. It can temporarily increase disk activity and contend with other scans. If the FAQ shows a pending scan, normal block comparisons can still continue.
- Observations live under `data/postgres/mainnet` in the app’s storage. Keep this directory in Umbrel backups. For a manual filesystem copy, stop the app first. [Upstream](https://github.com/0xB10C/miningpool-observer/blob/56c211944278d14ef41ab7ce2dd8aebb0c77bae2/docs/self-hosting.md) estimates roughly 150 MB per month. Actual growth depends on the number of differences per block.

## Build and verification

The [dedicated image repository](https://github.com/dennysubke/miningpool-observer-umbrel) builds [commit 56c21194](https://github.com/0xB10C/miningpool-observer/tree/56c211944278d14ef41ab7ce2dd8aebb0c77bae2) with the upstream Cargo lockfile on native AMD64 and ARM64 runners. The [Dockerfile](https://github.com/dennysubke/miningpool-observer-umbrel/blob/6f6381dc953160930e63479d8b439bac5a633778/Dockerfile) verifies the source archive. The [build workflow](https://github.com/dennysubke/miningpool-observer-umbrel/blob/6f6381dc953160930e63479d8b439bac5a633778/.github/workflows/image.yml) publishes the [container image](https://github.com/dennysubke/miningpool-observer-umbrel/pkgs/container/miningpool-observer). Compose pins the multi-platform image and PostgreSQL by digest. No compilation or binary downloads run on first launch.

The [packaging patch](https://github.com/dennysubke/miningpool-observer-umbrel/blob/6f6381dc953160930e63479d8b439bac5a633778/first-run.patch) lets the FAQ show a pending scan on a fresh installation. The isolated regtest fixture skips mainnet-only UTXO scans and accepts low-difficulty block hashes for detail pages. Mainnet retains the original hash checks.

The [installation test](../.github/workflows/miningpool-observer.yml) boots a disposable umbrelOS system, installs Bitcoin Node and the app, creates two competing spends, checks the comparison and database grants, signs in through Umbrel, visits the result pages and verifies history after a restart. Regtest does not measure live mainnet performance.

[Project and original icon © 2021 0xB10C, MIT license](https://github.com/0xB10C/miningpool-observer/blob/56c211944278d14ef41ab7ce2dd8aebb0c77bae2/LICENSE). The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-miningpool-observer) uses real observations from the [public instance](https://miningpool.observer). Your node will see different data.
