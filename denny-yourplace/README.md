# Your Place on Umbrel

Make a 3D model of your neighbourhood, design a street map poster or prepare a model for your 3D printer. Your Place runs in the browser on your phone or computer. You need a browser with WebGL 2, internet access and an Umbrel login. No additional account or API key is required.

## Try a city

1. Open **Your Place** from Umbrel, usually at [https://umbrel.local:13033](https://umbrel.local:13033). Trust the local Umbrel certificate and sign in. The controls follow your browser language. You can also choose English, German, Spanish or Brazilian Portuguese.
2. Select a sample city, search for a place or enter coordinates such as `53.07582, 8.80716` for Bremen. The location button asks for your permission.
3. Drag to turn and tilt the model. Pinch or scroll to zoom. Use two fingers or Shift-drag to move sideways. Double-click or double-tap to rebuild around a different point.
4. Choose an area from 300 m to 4 km across. Try **By height** to compare buildings. Select a building and choose **Height and roof** to adjust your model. Some heights are estimates and complex outlines may keep a flat roof.

## Keep or share a model

Open **Share or export** in the top right.

- **Poster** saves a PNG of the current view or a street map. You can change the title, subtitle and coordinates before downloading.
- **3D print** saves an STL. Choose **In colour** for a 3MF and assign filaments to buildings, roads, water and parks. Split a large model into tiles to fit the print bed. Check the preview and scale in your slicer.
- **Copy link** saves the location, view, pin and up to 30 building corrections in the URL. Anyone with the link can read the coordinates. Opening the link on this installation also requires network access and an Umbrel login. Share a downloaded file if the recipient cannot reach your Umbrel.

Your browser stores preferences, cached data and corrections on this device. Clearing site data can remove them. Umbrel backups do not include browser storage. Save a link to revisit a view and keep downloaded files for an exact copy. Reopening a link loads current map data.

## Data sources and privacy

The app and its code come from your Umbrel. Your browser contacts external services directly when you look up a place or open a model. These requests can reveal your IP address and the selected location.

- [Photon](https://photon.komoot.io/) receives search suggestions and coordinate lookups. [Nominatim](https://nominatim.org/) handles submitted searches when needed.
- [OpenFreeMap](https://openfreemap.org/) provides map tiles using the [OpenMapTiles](https://openmaptiles.org/) schema. The app can fall back to public Overpass endpoints at overpass-api.de, overpass.private.coffee and maps.mail.ru.
- [Mapzen terrain tiles](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) on AWS provide elevations. Public services can be busy or rate limited. If a model fails, wait and retry or choose a smaller area.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Keep the attribution with maps and models you share. The external OpenStreetMap editor link opens a separate website at the selected coordinates.

## Package details

This package uses [Your Place 1.9.1](https://github.com/yourplace3d/3d-city/tree/bfa971b0683c1f80867852b41d778fd34dda1143), before upstream added usage counters. The [Umbrel patch](../.github/tests/yourplace/umbrel.patch) removes public search engine metadata and the offline service worker so that it cannot serve cached pages after logout. It also adapts the help page to the Umbrel login.

The authenticated Umbrel proxy is the only entry point. The pinned NGINX image supports Linux AMD64 and ARM64. It runs as UID 101 on an internal network, with a read-only root filesystem and no Linux capabilities. On startup it checks the packaged archive and extracts it to temporary memory. No database or installation build is needed.

Maintainers can run `bash .github/tests/yourplace/build.sh --check` from the store root with Node 24, npm, Git, curl and GNU tar. This verifies the source archive, runs the unit tests and TypeScript checks, and compares the rebuilt site with the shipped files. Omit `--check` to regenerate the archive and checksum. The install tests use a small synthetic neighbourhood to exercise WebGL and the three download formats without calling public map services.

[Upstream documentation](https://github.com/yourplace3d/3d-city#readme) · [MIT licence](LICENSE) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
