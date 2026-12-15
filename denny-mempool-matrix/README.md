# Mempool Matrix for Umbrel

[Mempool Matrix](https://github.com/MiguelMedeiros/mempool-matrix) turns transactions in your local Bitcoin mempool into digital rain. The community package uses the [1.0.7 release](https://github.com/MiguelMedeiros/mempool-matrix/releases/tag/v1.0.7) for AMD64 and ARM64.

## Getting started

1. Install **mempool** from the official Umbrel store. Wait for Bitcoin Node and Electrs to sync and check that mempool shows current blocks.
2. Install **Mempool Matrix** from Denny's store. Open it through Umbrel over HTTPS on port 3033. Trust the Umbrel LAN certificate on your device.
3. Choose **Settings** for visual modes, **Search TX** for a transaction, or **Full statistics** for charts. Some labels are in Portuguese.

The dashboard uses Umbrel authentication. The app talks to the local mempool frontend over the internal Docker network. It receives no Bitcoin RPC credentials. The **node explorer** link uses the Umbrel LAN hostname and port 3006, even if you change the API. This link requires LAN access and local name resolution.

## Changing the data source

By default, no configuration is needed. To use a different mempool.space-compatible REST endpoint, paste the app's password from **Default credentials** into **token administrativo** under **Settings**. Click **desbloquear configurações**, enter the API URL ending in `/api`, choose **testar conexão** and then **salvar fonte**. The unlock token remains in the current browser session. Keep it private.

A remote provider sees your requests, including transaction IDs. Saving changes the source for every user and the history collector. Existing history is retained. To restore automatic local discovery, stop the app, back up and remove only `data/runtime-config.json`, then start it again. A temporary outage of the local API does not switch the app to a public service.

## Storage and troubleshooting

- The app records one sample per minute under `data/mempool-history/`. The default retention is 30 days. Shortening it in Umbrel app settings deletes older samples.
- Back up the entire `data/` directory, including any saved source configuration. Only this directory is persistent. It must be writable by UID and GID 1000.
- If the dashboard is reconnecting, check the selected API and sync status. The app health check only tests the web server. The browser may show its last cached snapshot while disconnected.

[Upstream documentation](https://github.com/MiguelMedeiros/mempool-matrix/tree/v1.0.7/docs) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
