# PaperCraft on Umbrel

A digital notebook for handwriting, sketches and PDF annotation

## Start a notebook

1. Install **PaperCraft** from Denny’s Umbrel App Store. Keep **Require Umbrel login** enabled. The first launch needs access to GitHub to download the web app.
2. Trust the Umbrel HTTPS certificate on your device. Open [PaperCraft](https://umbrel.local:6684/) in a current browser with WebGL 2. Substitute your Umbrel hostname if you changed it.
3. Choose **Start Studying**, enter a nickname and choose **Start Session**. A local profile needs no separate password. Anyone using the same browser profile can access its local notebooks.
4. In the library, select **+ New → Create Notebook** and choose a cover and paper style. To annotate an existing file, choose **+ New → Import PDF** or drag the PDF into the app.

## Sync with your Umbrel

The sync server is included. Each browser needs its own Umbrel session. Keep **Require Umbrel login** on, since anyone who can open the app can register an account.

1. Open your profile in the upper right. Under **Sync → Self-Hosted Server**, enter the address from your browser, for example `https://umbrel.local:6684`. Include the HTTPS scheme and port. Leave off any path. Choose **Test** and look for **Connected**. If **Save** is still enabled, select it.
2. **To upload an existing local library**, export a backup first. Return to **Profile** and choose **Sync** on the local account. Enter your email address and a dedicated password, then choose **Create Server Account & Sync**. Wait until the upload finishes.
3. **To start with an empty server library**, choose **Add Account → Create Account** instead. Use an email address and a dedicated password. Save the password in a password manager.
4. On another device, open the same app through Umbrel. Configure the same sync address, then choose **Add Account → Sign In** with your PaperCraft credentials. Check that the expected notebooks appear before clearing any local data.

To keep different interface sizes on your phone and desktop, turn off **Sync app scale across devices** in **App Scale**. Your notebooks will still sync.

The internal sync port is private. The default address `127.0.0.1:8787` points to your current device. Use the Umbrel URL above for this package. The protected endpoint is intended for browsers with an active Umbrel login. Standalone desktop and mobile clients cannot use the Umbrel session from your browser.

## Keep a backup

**Local-only notebooks live in your browser’s IndexedDB on this device.** Umbrel backups do not contain local-only notebooks. Use the same browser profile, hostname and port each time. Opening the app by IP address or in another browser gives you a different library.

Before clearing site data, switching devices or changing the Umbrel hostname, open **Package Backup** at the top of the library and choose **Export Complete Package (.pcraftpkg)**. Keep the downloaded file somewhere safe. Use **Import Complete Package (.pcraftpkg)** in the same menu to restore it. Avoid private browsing for notebooks you want to keep.

If the library looks empty, reopen the original address in the original browser profile and export a copy before making changes.

**Synced notebooks and accounts** are stored in `data/sync/` on Umbrel. Include this folder in backups. For a manual backup, stop the app first and copy the entire folder, including `papercraft.redb` and `server_meta.json`. Restore both files together with the app stopped. Sync can propagate deletions, so keep separate exports of important notebooks.

## How it runs

The package serves Alyx Labs’ unmodified web beta and a [community build](https://github.com/dennysubke/notebook-sync-umbrel) of the matching upstream server CLI on AMD64 and ARM64. Both containers run as UID 1000 with read-only root filesystems. Only Umbrel’s HTTPS proxy exposes a port. Nginx serves the web app and forwards requests under `/api/v1/` to the server on an internal network. It removes the browser cookie before forwarding.

At startup the web container checks the cached release against a pinned SHA-256 digest. If the file is absent or invalid, it downloads and verifies a fresh copy. The replaceable ZIP in `data/cache/` is excluded from backups. If the first launch stalls, check Umbrel’s internet connection and access to GitHub release downloads, then restart the app.

[Project](https://github.com/Alyx-Labs/papercraft) · [Release notes](https://github.com/Alyx-Labs/papercraft/releases/tag/v0.16.2) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
