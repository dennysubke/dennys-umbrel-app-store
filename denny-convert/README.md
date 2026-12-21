# Convert to it! for Umbrel

[Convert to it!](https://github.com/p2r3/convert) runs file conversions in the browser. Umbrel serves the interface, format index and conversion tools. The web service has no upload endpoint or access to Umbrel Files.

## Convert a file

1. Open the app from Umbrel. The default address is `https://umbrel.local:53947/convert/`. Keep **Require Umbrel login** enabled. No second account is needed.
2. Select a PNG image or drag it onto the page. The app detects the input format. If it asks, choose a format and click **Next**.
3. Search for **WebP**, select it and click **Convert**. Choose **Save 1 file** to download the result. For a batch, select files of the same type together.

Use a current browser that trusts your Umbrel HTTPS certificate. The app uses shared memory and WebAssembly. Open it in its own tab and keep it open until the download finishes. Some conversions need several steps and can lose information. Keep the originals and check the result.

## Where files go

The computer or phone running the browser supplies the memory and CPU. Converting a large video can use considerable memory on that device. Try a smaller batch if a tab runs out of memory. Downloads follow your browser settings. Browser preferences stay in your browser. The app has no server-side user data to move or restore.

## Package details

- Upstream [revision 2765ef0](https://github.com/p2r3/convert/commit/2765ef0147b6bd94367261b547af56c9c552a4b4), distributed under [GPL-2.0-or-later](LICENSE.convert).
- The upstream project publishes rolling Docker builds with no versioned app tag. The Compose file pins the multi-platform index by digest. Check the source revision on both Linux AMD64 and ARM64 before updating the index and manifest together.
- Only the Umbrel proxy joins the shared network. Nginx runs as UID 1000 on an internal network with a read-only filesystem, a temporary directory in RAM and all Linux capabilities dropped. The configuration preserves upstream browser isolation and uses relative redirects so HTTPS and the external port survive the proxy.
- No database, credentials, shared folders or extra host ports are required.

The [store icon](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-convert) uses the [upstream logo](https://github.com/p2r3/convert/blob/2765ef0147b6bd94367261b547af56c9c552a4b4/src/ui/img/logo.svg) from Font Awesome Free 7.2.0, © 2026 Fonticons, Inc. The icon is scaled and colored for the store under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The gallery uses the upstream web interface with sample files.
