# TxStreet on Umbrel

A live street view of your Bitcoin mempool

This Bitcoin-only community edition adapts [TxStreet](https://txstreet.com/) for the Bitcoin Node already running on your Umbrel. Your own node supplies the transactions, fees and blocks. Different nodes can see different transactions.

## Getting started

1. Install **Bitcoin Node** and let it sync. A pruned node works. There is no need to enable a transaction index, install a block explorer or connect a wallet.
2. Install **TxStreet** from Denny’s Umbrel App Store and open it from your dashboard. The default LAN address is [umbrel.local:8959](https://umbrel.local:8959). Keep Umbrel login enabled.
3. Select a passenger or transaction to see the fee, virtual size, time first seen and estimated bus. Enter a full transaction ID to check your mempool and the six most recent blocks. Keep a transaction open to watch for confirmation.
4. Select the first bus to see its estimated load. **Blocks** lists recent departures. The controls above the street pause animation, expand the view and explain the display. Pausing motion leaves the node connection active.
5. Add the TxStreet widget from the Umbrel dashboard for the pending count, mempool size, latest block height and transaction count in that block.

## What the street means

Each passenger represents a transaction. Larger transactions have larger characters. Higher fee rates receive priority for boarding. A bus represents an estimated block of up to one million virtual bytes. Miners select the actual contents, taking dependencies, packages and their own policies into account. A transaction can leave the mempool without being confirmed. Check its ID to verify inclusion. The minimum fee is the node’s admission threshold.

The scene animates a selection of recent and high-priority transactions. The list shows up to 50. Above 16,000 pending transactions, **Sample view** limits the amount of data Core has to return. The street uses a rolling sample for illustrative boarding and omits individual bus predictions. Above 500,000, it relies on new arrivals and direct lookups. The overview and widget always use node totals. History is limited to the six latest available blocks, including after a restart.

## Connection and privacy

- The Node.js service subscribes to Bitcoin Core’s ZeroMQ sequence feed. Read-only RPC calls supply the actual transaction and block details. Periodic reconciliation and reconnects handle dropped messages and reorganizations. If ZeroMQ is unavailable, TxStreet falls back to polling. During initial sync it displays progress and retries automatically.
- The service receives the node’s RPC credentials from Umbrel. Treat access to its container and environment as sensitive. The client only sees the dashboard data. There is no generic RPC endpoint, transaction submission or wallet interface. No Bitcoin files, Docker socket or extra host ports are mounted or exposed.
- All software and artwork needed at runtime are local. Selecting the TxStreet logo opens the original project in a separate tab. TxStreet does not send searches to a public explorer. The in-memory view is rebuilt from the node on every restart. There is no app database to back up.
- If the connection stays offline, check Bitcoin Node’s status, then restart TxStreet after any change of provider or credentials. A quiet street with a live connection means your node has few or no new transactions.

## Implementation and credits

This is version 1.0.0 of the community adaptation. It uses the TxStreet Bitcoin graphics and walking cycles with a dedicated canvas renderer and a new local backend. It does not include the multi-chain processor, third-party price data, advertising or NFT services.

The original [TxStreet frontend at f791394](https://github.com/txstreet/txstreet/tree/f791394b9bc3cc29136aa0b42f2087ef436b80d1) by [tomx-eth](https://github.com/tomx-eth) supplies the character and street atlases, branding and animation conventions. Copyright © 2023 TxStreet.com. See the [MIT license](assets/LICENSE).

The public Node.js runtime image is pinned to a multi-architecture digest for AMD64 and ARM64. The app has no npm dependencies or startup downloads. Umbrel refreshes the top-level templates on update. They contain literal application code. The tests reject accidental shell substitutions. The assets directory contains the pinned upstream files installed on first use. Future changes to these assets must include an update migration.

Run `node --test .github/tests/txstreet/core.test.mjs` from the store root. The [installation workflow](../.github/workflows/txstreet.yml) uses disposable umbrelOS instances and a private Bitcoin regtest chain for the browser checks. Report packaging issues [in the community store](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
