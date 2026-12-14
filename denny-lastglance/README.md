# lastGLANCE on Umbrel

A tracker for recurring chores and keeping in touch

## Get started

1. Open lastGLANCE from the Umbrel dashboard. The usual address is `https://umbrel.local:18278`. Trust the Umbrel certificate on your device so the browser can use offline features and encrypted sync. Keep **Require Umbrel login** enabled. No separate lastGLANCE account is needed.
2. Choose **Get Started** to try the sample chores or **Clear sample data** to start with an empty list. Add a chore and set an interval in days. Choose **Done** to record it, or open the chore to add a note or an earlier date.
3. Switch to **People** and choose **Add person**. Add a birthday, set an interval in weeks or simply keep a record of calls and visits. Group people into circles if you like.
4. Open **Journal** in either workspace and select a date range. **Export CSV** downloads that view.

## Keep a backup

Umbrel serves the web app. Records live in IndexedDB in the browser profile for the exact protocol, hostname and port you used. A different browser, another hostname or a switch from HTTP to HTTPS opens separate storage. Return to the original address to export your data. Signing out of Umbrel leaves the local records on that device. Use separate browser profiles on shared devices.

Choose **Settings → Backup & Restore → Export backup** and keep the JSON file somewhere private. It contains both chores and people. **Import backup** replaces current records, including on synced devices if sync is active. Export first. Clearing browser data or closing a private browsing session can erase the only copy. Umbrel backups do not cover browser storage.

## Optional sync

Open **Settings → Cloud Sync** to connect your own WebDAV, Nextcloud or GLANCEvault server. No sync service ships with this package. Use HTTPS and a dedicated app password for WebDAV. The bundled proxy on Umbrel forwards the credentials to your chosen server. Keep your encryption passphrase safe.

For a trusted WebDAV server that resolves to a private address, change `WEBDAV_PROXY_BLOCK_PRIVATE` from `1` to `0` in the Umbrel app settings. This allows everyone with access to lastGLANCE to make requests to private network destinations. Leave the default in place if you use a public endpoint or do not sync. The setting affects the WebDAV proxy only.

## Package

The [upstream 3.4.0 image](https://github.com/krelltunez/lastGLANCE/releases/tag/v3.4.0) is pinned by digest for AMD64 and ARM64. Nginx serves the web app on internal port 8080 and forwards the WebDAV route to the bundled Node.js service on loopback. Both processes run as UID 101 with a read-only root filesystem. Only Umbrel publishes the app port.

[Project](https://github.com/krelltunez/lastGLANCE) · [MIT license](https://github.com/krelltunez/lastGLANCE/blob/v3.4.0/LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-lastglance) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
