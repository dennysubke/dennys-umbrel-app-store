# Libre Closet on Umbrel

A digital wardrobe for cataloging clothes and planning outfits

## Plan your first outfit

1. Open Libre Closet from the Umbrel dashboard. Use the local HTTPS hostname on your certificate, usually [umbrel.local](https://umbrel.local:18274/wardrobe).
2. In **Wardrobe**, select **New Garment**, enter the name and category, then save. Open the item to add a photo. You can also record the size, colors and washing instructions.
3. In **Outfits**, select **Build Outfit**. Pick items for each layer, give the outfit a name and save it.
4. Use the calendar icon on a saved outfit to pick a date. In **Calendar**, mark it as worn or change your plans.

## Access and privacy

Keep **Require Umbrel login** enabled. Everyone who can open the app shares one wardrobe and can change or delete items. Registration, separate Libre Closet accounts and account-based invitations are disabled. Copied links use your local Umbrel hostname and still require access to the app. Never share your Umbrel password.

Use the home screen web app on trusted devices only. Your browser may keep pages and photos available offline, even after you sign out. Reconnect before making changes. Set `PWA_ENABLED` to `false` in the Umbrel app settings to stop registering the service worker. Clear this site's browser data on each device to remove an existing worker and its cache.

You can decline the location prompt and still plan outfits. If you allow location access, the server sends coordinates to [Open-Meteo](https://open-meteo.com/) for forecasts. Opening the detailed weather view can also send them to [Nominatim](https://nominatim.openstreetmap.org/) for a place name.

## Storage and recovery

The official image runs on AMD64 and ARM64. The app runs as an unprivileged user on a dedicated network. Only Umbrel's proxy exposes a port. A small startup module disables the upstream request logs that would otherwise record cookies and coordinates. It also generates temporary keys for the unused push notification service.

SQLite and uploaded images live together in the private `data` folder. No other Umbrel apps or cloud accounts are required. Use Umbrel backups. For a manual copy, stop the app first and save the complete directory, including any SQLite journal files. Restore the directory with its original ownership while the app is stopped.

[Source code](https://github.com/Lazztech/Libre-Closet) · [Release notes](https://github.com/Lazztech/Libre-Closet/releases/tag/v0.6.0) · [AGPL-3.0](https://github.com/Lazztech/Libre-Closet/blob/v0.6.0/LICENSE)
