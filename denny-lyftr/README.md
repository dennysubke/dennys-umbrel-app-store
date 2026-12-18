# Lyftr on Umbrel

[Lyftr](https://github.com/Cawlumm/lyftr) stores workouts, routines, nutrition and weight history on your Umbrel. This package uses the upstream [v0.1.0-beta.15](https://github.com/Cawlumm/lyftr/releases/tag/v0.1.0-beta.15) web and API images for Linux AMD64 and ARM64.

## Create your account

1. Install Lyftr from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the local Umbrel certificate on your device.
2. Copy the generated password from Lyftr’s app settings in Umbrel. Open Lyftr from the dashboard and select **Create account**.
3. Enter your email, choose your own Lyftr password and paste the copied value into **Invite code**. Use your email and personal password on subsequent visits.

The code protects registration even on a fresh installation. There is no demo login. Lyftr handles sign-in directly so the Android app can use the same API as the browser. Anyone who can reach the app can see the sign-in page. Keep the invite code private and use a trusted network.

To connect [Lyftr for Android](https://lyftr-app.pages.dev/mobile/), trust the Umbrel CA on the phone and enter the HTTPS address shown in your browser, including port `13040` and without `/api`. For example, use `https://umbrel.local:13040` if your Umbrel is named `umbrel.local`. The phone needs a route to your server.

## App settings

- **REGISTRATION** defaults to `first-user`. It accepts a registration only while the account table is empty. Choose `closed` after setup to prevent new accounts even if that table is emptied. To add another person, select `open`, share the code privately and return to `closed` after signup. Each account has its own logs.
- **CORS_ORIGIN** defaults to the local HTTPS address. If you also use a reverse proxy, include both full origins, for example `https://umbrel.local:13040,https://gym.example.org`. Omit trailing slashes.
- **OEDB_CATALOG_URLS** uses the upstream [exercise catalog](https://github.com/Cawlumm/open-exercise-db) by default. Allow time for the initial download. Lyftr checks for updates daily and fetches exercise images as needed. Use `off` to skip catalog sync or supply a [mirror](https://lyftr-app.pages.dev/configuration/). You can create custom exercises.

Food searches and barcode lookups send the query or barcode to Open Food Facts. You can enter meals manually. Treat app logs as private since API requests can include search terms.

## Backup and recovery

Lyftr is in beta. Use **Settings** in Lyftr to download a JSON export of your account or a workout CSV. For a full backup, stop Lyftr in Umbrel and save the complete `lyftr` directory under the app’s data root (normally `data/lyftr`). It contains `lyftr.db`, any SQLite sidecar files, uploaded exercise photos and cached thumbnails. Protect backups like the original data.

To restore, stop the app, retain a copy of the current directory and restore the saved directory with ownership `1000:1000`. Start Lyftr and verify the account and recent entries. If the registration screen unexpectedly returns, check the selected storage and database before creating another account.

## Package details

Umbrel serves HTTPS on port 13040. The web server and API share a private Docker network. Neither service publishes its own host port. Both use the upstream health checks, a read-only root filesystem and UID/GID 1000. Umbrel derives a signing key separately from the invite code. The web service keeps Lyftr’s proxy routes, import limits and browser security headers.

See the [upstream documentation](https://lyftr-app.pages.dev/) for application help. Report packaging issues in the [store tracker](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
