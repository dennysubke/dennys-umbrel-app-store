# PaperCraft on Umbrel

A digital notebook for handwriting, sketches and PDF annotation

## Start a notebook

1. Install **PaperCraft** from Denny’s Umbrel App Store. Keep **Require Umbrel login** enabled. The first launch needs access to GitHub to download the web app.
2. Trust the Umbrel HTTPS certificate on your device. Open [PaperCraft](https://umbrel.local:6684/) in a current browser with WebGL 2. Substitute your Umbrel hostname if you changed it.
3. Choose **Start Studying**, enter a nickname and choose **Start Session**. A local profile needs no separate password. Anyone using the same browser profile can access its local notebooks.
4. In the library, select **+ New → Create Notebook** and choose a cover and paper style. To annotate an existing file, choose **+ New → Import PDF** or drag the PDF into the app.

## Keep a backup

**Local notebooks live in your browser’s IndexedDB on this device.** Umbrel hosts the web app. Its backups do not contain your local notebooks. Use the same browser profile, hostname and port each time. Opening the app by IP address or in another browser gives you a different library.

Before clearing site data, switching devices or changing the Umbrel hostname, open **Package Backup** at the top of the library and choose **Export Complete Package (.pcraftpkg)**. Keep the downloaded file somewhere safe. Use **Import Complete Package (.pcraftpkg)** in the same menu to restore it. Avoid private browsing for notebooks you want to keep.

If the library looks empty, reopen the original address in the original browser profile and export a copy before making changes.

## Optional sync

This package serves the web app only. To sync across devices, run a compatible [PaperCraft server](https://github.com/Alyx-Labs/papercraft/blob/v0.16.0/docs/self-hosted-sync-server.md) separately. Open your profile, choose **Add Account** and enter the server address and account details. Use a trusted HTTPS endpoint for a remote server. The default `127.0.0.1:8787` refers to the device running the browser. Back up the server separately.

## How it runs

The package serves Alyx Labs’ unmodified web beta on AMD64 and ARM64. On startup the container verifies the cached release against a pinned SHA-256 checksum. If the file is absent or invalid, it downloads and verifies a fresh copy. Only the ZIP in `data/cache/` persists on Umbrel. This replaceable cache is excluded from backups.

A non-root Nginx process serves the extracted files from temporary storage behind Umbrel’s authenticated proxy. No additional host ports are required. If the first launch stalls, check Umbrel’s internet connection and access to GitHub release downloads, then restart the app.

[Project](https://github.com/Alyx-Labs/papercraft) · [Release notes](https://github.com/Alyx-Labs/papercraft/releases/tag/v0.16.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
