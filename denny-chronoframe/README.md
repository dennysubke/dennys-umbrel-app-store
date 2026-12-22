# ChronoFrame for Umbrel

ChronoFrame organizes photos into a gallery and albums. Open a picture to zoom in, check its histogram and inspect the camera settings. For an Apple Live Photo, upload the image and the MOV with matching names, for example `Pier.heic` and `Pier.mov`.

## First launch

1. Open ChronoFrame from Umbrel. The usual address is `https://umbrel.local:28395/`. Trust the Umbrel HTTPS certificate on the devices you use. Keep **Require Umbrel login** enabled, especially before completing the wizard.
2. Select **Get Started** and create the administrator account. Use your own email address and a new password. Save the credentials for future dashboard sign-ins. There is no shared default password.
3. Give your gallery a name. Choose **Local** under **Storage**. Set the base path to `/app/data/storage` and keep `/storage` as the base URL. The default relative path, `./data/storage`, resolves to the same directory.
4. You can leave the map token blank. Finish setup and open **Dashboard → Photos**. Drop in a few files, then check **Queue management** for processing progress.

## Privacy and maps

Umbrel protects the entire app, including the setup wizard, image downloads and shared links. Anyone who can open the gallery can see its public photos. ChronoFrame uses a separate sign-in for administration. Album passwords do not control access to public URLs on external storage or a CDN.

Photo locations can be sensitive. Place-name lookup can send GPS coordinates to Nominatim or Mapbox, even if you have skipped the map token. Review **Site settings → Privacy** before uploading. You can remove location data from new uploads and use the batch action for existing photos. Keep an independent backup of originals if you need to preserve their GPS metadata.

For the built-in map styles, choose MapLibre with a MapTiler key or Mapbox with a public token under **Site settings → Maps and locations**. Restrict browser keys to your gallery's origin. See [map settings](https://github.com/HoshinoSuzumi/chronoframe/blob/v1.3.3/docs/configuration/map-providers.md) for custom styles and place-name services.

## Storage and recovery

The persistent directory `data/chronoframe/` maps to `/app/data` inside the container. It includes the SQLite database, settings, local photos, previews and the automatically generated `.session-password` and `.app-secret` files. Keep the whole directory together, including hidden files and any key targets. To move or restore a library, stop the app, copy the directory with its permissions intact and start the app again. Back up S3 and OpenList objects separately.

Uploads share up to 1 GiB of temporary space in memory. Start with smaller batches on low-memory devices. The app creates previews and processes metadata in the background. Adjust the worker count in ChronoFrame if a large import puts pressure on memory.

## Package and credits

The upstream [ChronoFrame 1.3.3 source](https://github.com/HoshinoSuzumi/chronoframe/tree/v1.3.3) corresponds to the [multi-platform image](https://github.com/HoshinoSuzumi/chronoframe/pkgs/container/chronoframe) pinned by digest for AMD64 and ARM64. The app runs as UID and GID 1000 with a read-only root filesystem on its own Docker network. Only Umbrel's gateway serves the web interface. No other Umbrel app is required.

ChronoFrame © 2026 ChronoFrame and contributors. See the [GNU AGPL v3](LICENSE) and [upstream licensing notes](LICENSING.md). The icon uses the [upstream camera mark](https://github.com/HoshinoSuzumi/chronoframe/blob/v1.3.3/apps/self-hosted/public/web-app-manifest-512x512.png) on the background color of the original touch icon. The three screenshots show the running app with sample albums, dates and landscape photos from [Unsplash](https://unsplash.com/license).

[Setup guide](https://docs.chronoframe.art/guide/getting-started.html) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [ChronoFrame issues](https://github.com/HoshinoSuzumi/chronoframe/issues)
