# OpenPlan3D on Umbrel

Draw a measured floor plan in 2D, furnish the rooms and explore them in 3D. Umbrel serves the editor and its built-in models. Your browser renders the scene and stores your designs.

## First plan

1. Open OpenPlan3D from Umbrel, usually at [https://umbrel.local:13030](https://umbrel.local:13030). Trust your Umbrel’s local HTTPS certificate on the editing device and sign in with Umbrel. There is no separate OpenPlan3D login.
2. Allow a few minutes for the first build. Keep about 2 GB of disk space free for temporary files. Setup shows its progress and refreshes automatically.
3. Choose **Use a Template** and pick a layout, or select **Start from Scratch**. Use **Build** to add walls and openings and **Objects** to place furniture. Select **3D** to orbit the model or try walkthrough mode. A WebGL 2 browser with hardware acceleration works best.
4. Save the project. Open **File** to download an editable JSON file or export a PDF, PNG, SVG or DXF.

## Keep a copy of your work

**Projects are stored in the browser’s IndexedDB for this exact address.** A different browser, profile, hostname or port has a separate library. Clearing site data, leaving private browsing or running low on storage can remove projects. Umbrel backups cover server files only.

- Select **Download library backup** in the project library. Keep the downloaded file somewhere safe, for example in Umbrel Files. Repeat after important changes.
- On another device, open **Restore library backup**, choose the file and restore the projects as copies. For a single plan, use **Download JSON** and **Import a Plan**. Use a project package ZIP when exchanging supported attachments.
- Use local files to import RoomPlan scans. This package runs without Firebase credentials. It disables analytics, cloud uploads and assistant sharing. Opening external planners, following hosted import links or using an optional AI provider can send data outside your network. Review the destination before using those options with private plans.

## How it runs

The [December 16 source snapshot](https://github.com/laanlabs/openPlan3D/tree/791cd8d9f3fd27c1b7ad2d3561efb947206ba3ca) uses the upstream Node adapter. The package version identifies the snapshot date. The [launcher](start.mjs.template) checks the source archive against its SHA-256 digest, installs dependencies from the upstream lockfile with install scripts disabled and builds in production mode. It checks the runtime before promoting it to the cache. Interrupted builds retry automatically.

The pinned Node 24 image supports Linux AMD64 and ARM64. The server runs as UID 1000 with a read-only root filesystem. Only the authenticated Umbrel proxy exposes the app. No host GPU access, external database, additional ports or user-supplied secrets are required.

The rebuildable site in `data/cache` is excluded from backups. A new build or a restore without that cache needs HTTPS access to GitHub and the npm registry. Restarts reuse the local build. If setup keeps retrying, check the web service logs, free disk space, DNS and internet access.

[User guide](https://github.com/laanlabs/openPlan3D/blob/791cd8d9f3fd27c1b7ad2d3561efb947206ba3ca/docs/user-guide.md) · [MIT license](LICENSE) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
