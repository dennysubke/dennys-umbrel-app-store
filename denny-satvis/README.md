# Satvis on Umbrel

Follow the International Space Station, look up a satellite by name or plan an evening outside. The browser calculates positions from orbital elements. These are estimates and get less accurate as the elements age.

## Find the next ISS pass

1. Install **Satvis** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). The first installation builds the web app, retrieves its models and prepares the local maps. Allow several minutes and a few gigabytes of free space for Docker’s build cache.
2. Open Satvis from your dashboard. A device named `umbrel.local` uses [https://umbrel.local:13045](https://umbrel.local:13045). Trust Umbrel’s local HTTPS certificate on each device. The first page switches to the globe when the catalog is ready.
3. In **Locations**, pick a point on the globe or use your current position. In **Satellites**, search for **ISS (ZARYA)** and open its details. Choose **Passes** to see the times, directions and maximum elevation for your location. Check the time zone shown in the app.
4. Choose **Track entity** to follow the station. Open **Sky** to see the view from the ground. You can drag the sky even without motion sensors. A pass above the horizon does not guarantee visibility. Daylight, clouds and Earth’s shadow all matter.

Use a current browser with WebGL 2 and hardware acceleration. Reduce the pixel ratio in **Graphics** or select fewer groups on slower devices. Allow location, motion and notification permissions only if you use those features. For alerts, keep the page open and allow notifications. There is no separate Satvis login.

## Maps and privacy

Natural Earth, the Tycho star field and the spacecraft models are served locally. The build also tries to fetch both sizes of NASA’s Deep Star Maps from Satvis and verifies all twelve faces before enabling them. You can use the globe without an account or API key. Third-party map layers, terrain, instrument imagery and linked viewers may contact external services from your browser and reveal the area you view.

For Cesium World Terrain and supported 3D surface layers, optionally set `SATVIS_ION_TOKEN` in the Umbrel app settings. Use a dedicated **public**, read-only Cesium ion client token restricted to your origin including the port. Providers may require additional permissions or billing. The token is readable by anyone who can open the app and may appear in settings and backups. Clear the setting to remove it. PostHog is disabled.

Keep **Require Umbrel login** enabled. Locations, preferences and bookmarks belong to the browser. Shared URLs can include coordinates and location names. Review a link before sharing it. A recipient still needs access to your Umbrel. Cached content may remain on a device after sign-out. Clear site data before handing a device to someone else.

## Catalog and maintenance

- The catalog service runs Satvis’s own Node.js refresh code. It fetches orbital data from [CelesTrak](https://celestrak.org/) on first use and every six hours. It checks SATCAT, [GCAT](https://planet4589.org/space/gcat/) and the [CEOS MIM Database](https://database.eohandbook.com/) daily. No hosted Worker or Cloudflare credentials are needed.
- Files under `data/catalog` survive restarts. Only complete JSON snapshots in `published` are mounted read-only into the web server. The updater keeps the last usable group if its source fails. If nothing can be updated, it retries in an hour. Only the updater needs outbound access. Neither service publishes a host port.
- If the setup screen persists, check internet access and the catalog logs. CelesTrak may temporarily limit downloads. Avoid repeated fresh installs. Reload an open tab to pick up a new snapshot. To check freshness, open [the local group index](https://umbrel.local:13045/api/groups.json) after signing in and look at each group’s `updated` field.
- The server cache can be regenerated. Back up browser bookmarks separately by saving view links. Uninstalling the app can remove the server cache. Docker reuses build layers on later starts.

## Source and credits

The web package uses version 1.0.0 from [Flowm/satvis at efa82804](https://github.com/Flowm/satvis/tree/efa8280485522898b9a0c78730db54ef781d06fa) by Florian Mauracher (MIT). It builds natively on AMD64 and ARM64. The build context contains only the packaging files under `hooks/build`. Checksums pin all three source archives and Git LFS objects. The runtime uses Node 24 and Caddy, with the read-only app behind Umbrel’s HTTPS proxy.

[Spacecraft models](https://github.com/Flowm/satvis-3d-models/blob/31ca896dcd278f4778ff8e06f0948834bcac2c58/models.yaml) by NASA and Florian Mauracher. See `/licences/models.yaml` for individual credits. The satellite bus and catalog data use J. McDowell’s GCAT and instrument data use the CEOS MIM Database, both under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Imagery courtesy of [Natural Earth](https://www.naturalearthdata.com/), including [Cesium tiles](https://github.com/Flowm/cesium-assets/tree/e5d7f66e81cb6a62a8f4dc6b0df6e707c2ea4c45/imagery) converted to WebP for levels 3–5. Deep Star Maps courtesy of [NASA’s Scientific Visualization Studio](https://svs.gsfc.nasa.gov/4851/). The store icon uses the upstream Satvis logo. Gallery views are captured from the packaged interface.

[Upstream documentation](https://github.com/Flowm/satvis#readme) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
