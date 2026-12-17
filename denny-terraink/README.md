# Terraink on Umbrel

This independent community package is based on [Terraink 0.5.1](https://github.com/yousifamanuel/terraink/tree/e634836c6af8b8f03a4525117bd5ec998e85c465) by Yousuf Amanuel. It serves a map poster editor from your Umbrel. Your browser renders the poster and creates the download.

## Make your first poster

1. Open Terraink from Umbrel, normally at [https://umbrel.local:17200](https://umbrel.local:17200). Trust your Umbrel LAN certificate and sign in. Allow a few minutes on first launch. The setup page refreshes automatically.
2. Enter a place name and **press Enter** to see matches. Select one and confirm with **OK**. You can also use **OK** to accept the first match, open the editor with the default city or enter coordinates in the location bar. Sharing your device location is optional.
3. Pick a **Theme** and **Layout**. Use **Text** to adjust the title. **Layers** controls details such as roads and buildings. Add a point of interest under **Markers** or a path under **Routes**.
4. Wait for the map to finish drawing. Select **Download** and choose **PNG**, **PDF** or **RSVG**. RSVG creates an SVG with separate raster layers. Large prints and multilayer exports can take time and use substantial browser memory. Try a smaller layout if necessary.

Use a current browser with WebGL 2 and hardware acceleration. A blank map can also mean the browser cannot reach the tile server. If name searches fail, check the geocoder setting and your Umbrel's internet access.

## Data and network access

Recent searches, preferences, favorites and saved themes stay in this browser profile for this address. Keep copies of your poster downloads. Umbrel backups do not capture browser storage. Clearing site data or changing the hostname, port or browser profile can make saved items unavailable.

- Your browser requests map tiles directly from [OpenFreeMap](https://openfreemap.org/). The tile coordinates reveal the area being viewed. Map data comes from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Keep the appropriate attribution when publishing your work.
- Umbrel forwards submitted searches and place-name lookups for coordinates to [Nominatim](https://nominatim.openstreetmap.org/). Moving the map or using device location can also trigger a coordinate lookup. Avoid confidential details and private addresses.
- The [public service policy](https://operations.osmfoundation.org/policies/nominatim/) limits use to occasional interactive requests, with a maximum of one request per second and no autocomplete or bulk lookups. The app searches on submission, caches results and spaces requests across browsers. For a different provider, set **NOMINATIM_URL** in Umbrel's app settings to the HTTPS base URL of a trusted Nominatim instance. Omit credentials, query strings and the final /search or /reverse path.
- No separate user account or API key is needed. The community build removes the Google Analytics loader, leaves ads off and serves its news and fonts locally.

## Package details

The web container runs as UID 1000 on Linux AMD64 or ARM64 with a read-only root filesystem, all capabilities dropped and privilege escalation disabled. Only the authenticated Umbrel proxy connects the private app network to Umbrel. There are no direct host ports or Docker socket mounts.

The [launcher](start.mjs.template) verifies the upstream archive against a SHA-256 digest and uses Bun 1.4.5 with the upstream frozen lockfile and dependency scripts disabled. The initial build needs GitHub and the npm registry. Allow about 1 GB of free space for setup. It removes temporary dependencies after verifying the output. Restarts reuse the local build in data/cache. This directory is excluded from backups. A restore without the cache rebuilds automatically.

**Community build · Source** in the footer and About panel downloads the corresponding source, lockfile, community changes and build instructions. The original [license](LICENSE) and [trademark notice](TRADEMARK.md) are preserved. Terraink is a trademark of Yousuf Amanuel. This package is independently maintained and has no official affiliation with the project.

[Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
