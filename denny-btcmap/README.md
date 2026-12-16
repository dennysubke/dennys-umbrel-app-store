# BTC Map on Umbrel

Find Bitcoin-friendly businesses, explore local communities and check how recently a place was verified. This community package runs the [BTC Map web app](https://btcmap.org) on your Umbrel. Browsing requires no account, wallet, Bitcoin node or API key.

## First launch

1. Open BTC Map from the Umbrel dashboard. Use your Umbrel hostname and trust its LAN certificate. A typical address is [https://umbrel.local:7935/map](https://umbrel.local:7935/map).
2. Allow several minutes for the first build. Leave roughly 2 GB of disk space free for downloads and temporary files. Setup shows the current step, refreshes automatically and retries an interrupted download. Later starts reuse the local build.
3. Search for a destination or pan and zoom. Click the search box to filter nearby businesses by category. Open a pin to check the address, hours, payment methods and last verification date. Details depend on community contributions.
4. Open **Areas** to browse communities or **Stats** to view the dashboard. Add the optional BTC Map widget to your Umbrel home screen for totals and the number of merchants verified in the last year. It refreshes every 15 minutes. Unavailable data is marked as offline or cached.

Use a browser with WebGL enabled for the interactive map. You can browse manually without granting location access.

## Network and storage

- Umbrel protects the app and its local API with HTTPS and the Umbrel login. The web service runs as UID 1000 on its own Docker network. Only the Umbrel proxy connects it to the shared network. The package publishes no extra ports and mounts no wallet or node data.
- The web server runs locally. Listings, searches, map tiles, community data and statistics still need the internet. BTC Map, OpenFreeMap and the selected map or geocoding providers can receive your IP address, map area, search terms or location. Browser location access is optional. This build removes the Umami analytics script.
- The map uses OpenStreetMap data. See the [map credits](https://github.com/teambtcmap/btcmap.org#attributions) and [OpenStreetMap attribution](https://www.openstreetmap.org/copyright).
- Place submissions and verification use the official site because its server credentials are private. Finish a new place by opening the btcmap.org link at the selected pin. Community submissions and verifications also use btcmap.org. Optional BTC Map accounts, saved places and public contributions use external services.
- Preferences, session information and the map cache live in your browser. The server stores only rebuildable files under `data/cache`, excluded from backups. A restore or an update may require another build. If setup keeps retrying, check disk space, DNS and HTTPS access to GitHub and the npm registry, then inspect the web service logs in Umbrel.

## Source

Based on [teambtcmap/btcmap.org at fa56f858](https://github.com/teambtcmap/btcmap.org/tree/fa56f8586245af893fc681ec3c143a5667a063f6) from December 16, 2026. The version is the snapshot date. The upstream code and the Umbrel adaptations are available under the [GNU AGPL v3](LICENSE).

The [startup script](start.mjs.template) verifies the source archive, pnpm 11.21.0 and the patch utility before using them. [The patch](umbrel.patch.template) adds SvelteKit's Node adapter and lockfile entries, the widget, a source link and the form handoff. The build uses a frozen lockfile and skips dependency installation scripts. It retains only production dependencies and the compiled site. The same pinned Node 24 image supports AMD64 and ARM64.

To inspect and build the adapted source outside Umbrel, use Node 24 and pnpm 11.21.0. Run these commands from this directory.

```sh
patch_file="$PWD/umbrel.patch.template"
git clone https://github.com/teambtcmap/btcmap.org.git btcmap-src
cd btcmap-src
git checkout --detach fa56f8586245af893fc681ec3c143a5667a063f6
git apply "$patch_file"
pnpm install --frozen-lockfile --ignore-scripts
VITE_UMBREL=1 pnpm build
HOST=127.0.0.1 PORT=3000 node build/index.js
```

[Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/teambtcmap/btcmap.org/issues)
