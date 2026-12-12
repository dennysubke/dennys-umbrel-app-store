# KellerLog on Umbrel

A wine cellar manager for inventory and tasting notes

## Add your first bottle

1. Install **KellerLog** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open the HTTPS link from the dashboard. Sign in as `admin` with the password under **Default credentials** in Umbrel.
2. Select **+**, enter the wine name and quantity, then save. Use the edit button to add a vintage, shelf location, label photo, barcode and tasting notes.
3. In **Inventory Mode**, use the plus and minus buttons to adjust counts. On a phone, allow camera access to scan a barcode. KellerLog looks it up in your own wine library. A wine with zero bottles stays in the library for later use.
4. To change the language or password, open the menu and choose **Language** or **User Management**. Umbrel continues to display the original password after you change it.

## Access and backups

Keep Umbrel sign-in enabled. The read-only menu at `/kiosk` is enabled by default. Anyone with access through Umbrel can read collection data, including notes, without a separate KellerLog login. Turn off **Enable kiosk** under **Kiosk Settings** to require a KellerLog account for the collection. Use a display you control for the guest view.

The optional origin map loads OpenStreetMap tiles and can send unknown region names to Nominatim. You can upload your own photos without a search account. The optional Brave image search has no API key configured.

Use Umbrel backups to preserve the entire `data/cellar` directory, including `wines.db` and `images/`. This keeps accounts, settings, photos and inventory together. **Backup & Import** can transfer wine records as JSON or CSV. These exports contain image paths and omit the photo files, user accounts and settings.

## Package details

Umbrel serves port 8939 and forwards requests to nginx. Only the proxy joins Umbrel’s shared network. The frontend and backend run as unprivileged users on a dedicated network. The backend uses a stable, per-install signing key. It creates the initial admin account only when the user table is empty.

Both [upstream images](https://github.com/KrapfalAT/kellerlog/tree/v1.5.0) are pinned by multi-platform digest for AMD64 and ARM64. In 1.5.0 the backend matches `PUT /wines/{wine_id}` before `PUT /wines/batch`. This package gives the existing batch handler priority so editing multiple wines works. Change quantities in Inventory Mode. The frontend allows the map’s Nominatim lookup, and both services omit event URLs containing session tokens from their access logs.

[KellerLog by KrapfalAT](https://github.com/KrapfalAT/kellerlog) · [Release notes](https://github.com/KrapfalAT/kellerlog/releases/tag/v1.5.0) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
