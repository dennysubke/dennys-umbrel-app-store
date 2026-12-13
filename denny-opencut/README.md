# OpenCut on Umbrel

A browser-based video editor with a multitrack timeline

## Make your first cut

1. Allow a few minutes for installation. Your Umbrel downloads a pinned source archive and dependencies, then builds the editor locally.
2. Trust the Umbrel LAN certificate on your computer. Open OpenCut from the dashboard in a current desktop version of Chrome or Edge with graphics acceleration enabled. The app uses HTTPS on port 8982 and your usual Umbrel login.
3. Choose **New project**, click the project name to rename it and select **Import**. Add video, images or your own audio files. Drag a clip to the timeline or hover over it and click **+**.
4. Trim a clip by dragging an edge. Select **Text** to add a title. Use the logo menu and **Exit project** to return to the project list.
5. Choose **Export** and expand **Format**. MP4 uses H.264 and WebM uses VP9. Available codecs depend on your browser, hardware and operating system. If one format fails, try the other. Check the downloaded video before clearing any data.

## Where your projects live

Your computer does the editing and encoding. OpenCut saves the project in IndexedDB and copies imported media to the browser’s private file system. Allow space for both the originals and the working copies. Open the **same HTTPS address on the same device and browser profile** to resume editing. A different hostname, port or browser has a separate project list.

**An Umbrel backup does not include these projects.** Clearing site data, using a private window or running low on browser storage can cause data loss. Signing out of Umbrel does not erase the browser’s local copy. Use separate browser profiles on shared computers. Keep the original media and export finished videos regularly. A rendered video cannot restore an editable timeline.

## What this package includes

The [OpenCut team](https://github.com/OpenCut-app/OpenCut#status) identifies Classic as the version behind [opencut.app](https://opencut.app/). This early beta uses the [May 17, 2026 source snapshot](https://github.com/OpenCut-app/opencut-classic/tree/cf5e79e919144200294fb9fed22a222592a0aeea). The manifest follows the last published [0.3.0 changelog entry](https://github.com/OpenCut-app/opencut-classic/blob/cf5e79e919144200294fb9fed22a222592a0aeea/apps/web/src/changelog/entries/0.3.0.md). The source repository is archived.

- The package builds the original projects and editor views with the upstream WebAssembly engine, a small browser navigation adapter and locally hosted Inter. It omits the marketing site, analytics, feedback form, unused server APIs and unfinished tabs. No database or OpenCut account is required.
- Freesound search requires a developer key upstream and is omitted. Import audio files through **Media**. Optional fonts, guide icons and caption models can contact Google Fonts, Brandfetch and Hugging Face or their delivery networks. Model downloads can be large.
- The web server runs as an unprivileged user on an internal network. Only Umbrel’s authenticated proxy exposes the app. No host GPU access, host ports or Docker socket are required. The server has no project data to migrate.
- Both AMD64 and ARM64 use the same source checksum, frozen dependency lock and digest-pinned images. The build needs an internet connection and extra memory and disk space. Rendering performance depends on the client computer. Mobile editing is experimental.

[MIT license](LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-opencut) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
