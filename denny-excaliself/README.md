# Excaliself on Umbrel

[Excaliself](https://excaliself.com/) adds accounts, folders, full-text search and live collaboration to the Excalidraw canvas. This package runs [0.19.0](https://github.com/maciekzygmunt/excaliself/releases/tag/v0.19.0) with PostgreSQL 17.12 on AMD64 and ARM64. It works independently of the [standalone Excalidraw app](../denny-excalidraw/).

## Create the first account

1. Install Excaliself from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store) on umbrelOS 2.0 or later. Trust your Umbrel’s local HTTPS certificate on each device.
2. Launch the app from the dashboard. For a device named `umbrel.local`, the address is `https://umbrel.local:13041`. Use the hostname shown by Umbrel.
3. Enter your email address and choose a new password. Select **Create admin & start**. The first account administers the instance. Keep **Require Umbrel login** on during setup.
4. Choose **New drawing**, name your board and start sketching. To bring over work from another Excalidraw installation, export it there and drop the `.excalidraw` files into Excaliself.

## Draw together

Use **Invite your team** or create invite links from Settings. Private drawings stay in your account until you share them. Team drawings are visible to all team members. On a private drawing, choose **Share** and decide whether the link permits viewing or editing.

By default, each visitor must also have access to this app through Umbrel. Once the administrator account is ready, you can turn off **Require Umbrel login** in the app’s Umbrel settings to admit people without Umbrel accounts. This makes the sign-in page reachable to anyone who can reach the app. A guest link can then grant access to the drawing without an account. Send links privately and revoke them with **Stop sharing**. A link does not give a visitor network access to your Umbrel.

## App settings

- `TRUSTED_ORIGINS` adds browser addresses alongside the local HTTPS origin. With a reverse proxy, enter the exact origin, such as `https://boards.example.org`. Forward the original Host and WebSocket upgrades. Separate multiple origins with commas. Only list addresses you control. Sign in separately at each address and copy links from the address your collaborators use.
- `IMAGE_UPLOADS_PER_MINUTE` limits pasted or uploaded images per IP and live drawing. The default is 30. A proxy may make several clients appear to share one address.

## Storage and recovery

All accounts, boards, images, comments and folders live in the app’s PostgreSQL database. Umbrel can move the app data root to another drive. The database has no published port. The web service uses a dedicated database owner role. Umbrel derives the signing key, database password and database administrator password separately.

Before an update, stop Excaliself in Umbrel and back up the entire `postgres` directory under the current app data root (normally `data/postgres`). Keep the backup private. To restore on the same Umbrel with PostgreSQL 17, stop the app, keep a copy of the current data and restore the directory with its original ownership and permissions. Start the app and check a known drawing. A different Umbrel seed produces different credentials. For migration to another installation, follow the [upstream database backup guide](https://excaliself.com/docs/backup-restore/).

See the [Excaliself documentation](https://excaliself.com/docs/) or report packaging issues in the [store tracker](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
