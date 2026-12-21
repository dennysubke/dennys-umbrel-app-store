# Dawarich on Umbrel

Keep a location history on your Umbrel. Browse routes on a map, review visits on a timeline and compare travel distances in Insights. You can also import GPX, GeoJSON and Google Maps Timeline exports.

## Update from 0.30.8

1. **Back up the complete app before updating.** Allow imports and background jobs to finish. Keep the original tracking files and any unsent points on your phone. If you still use the original demo account, change its email and password before the update.
2. Update Dawarich in place from the Community App Store. Do not uninstall it. Keep the app running during startup. The database migration and the background updates for places, tracks and statistics can take time on a large history. Administrators can check the queues at `/sidekiq`.
3. Open Dawarich over HTTPS on the same port, **8955**. Sign in again with your existing Dawarich account. Confirm that your previous points are visible. If an updated installation asks you to create an administrator, stop and check the database mount and backup before proceeding.
4. Check the server URL on the phone and follow the connection steps below. Confirm that a new point appears on the web map before clearing anything on the phone.

## First installation

Install the app on umbrelOS 2.0 or later and open it from the dashboard. Keep **Require Umbrel login** enabled. Create the first Dawarich administrator with your own email and a unique password. There are no default credentials on a new installation.

## Connect an iPhone

1. On the phone, install and trust the HTTPS certificate from your own Umbrel. Use Safari to open the server, usually [https://umbrel.local:8955](https://umbrel.local:8955). Use your actual Umbrel hostname if it differs.
2. In the Dawarich web interface on another screen, open **Account → API access → Show API key and QR code**. Confirm with your **Dawarich password**. Treat the QR code like a password.
3. In the Dawarich app, choose **For self-hosters** and scan the QR code. For **Manual Setup**, use the same HTTPS address and the Dawarich API key. Leave off the `/api/v1` path. Never enter your Umbrel password in the tracking app.
4. Allow location access and enable tracking and uploads. The phone must be able to reach your Umbrel to sync. A local address works on your home network. When away from home, reconnect to that network or use a trusted private connection.

Opening `/api/v1/health` on your server should return JSON with status `ok`. If it redirects to a login page, check the address and any extra proxy in front of Umbrel. If an upload is rejected, verify the key and check that the phone trusts the certificate. Avoid sharing API keys, QR codes or location records in issues.

For a custom HTTPS address, set `APPLICATION_HOSTS` on the `app` service in Umbrel's advanced environment settings. The value replaces the entire list. Include your custom hostname, your local Umbrel hostname, `localhost` and `127.0.0.1`, separated by commas without schemes or paths. Keep `127.0.0.1` for the container's health check. Make sure a reverse proxy preserves the original host and HTTPS scheme.

### HTTP 422 when showing the QR code

Update Dawarich in place to **1.26.0-patch.1** or later. Close the old browser tab, reopen Dawarich from Umbrel and repeat step 2. You can keep your existing API key. There is no need to reset your password, regenerate the key or reinstall the app.

[Dawarich 1.26.0](https://github.com/Freika/dawarich/issues/4150) could cause the browser to send `Origin: null` when submitting the confirmation form. This package sets `Referrer-Policy: same-origin` on the API key page so Rails can verify the request. If you use an additional reverse proxy, check that it preserves this header.

## Storage and recovery

The app keeps the existing PostgreSQL 17 database named `dawarich_development` under `data/db_data`. The name is intentional. Both Rails and its embedded Sidekiq worker run in production mode. PostGIS 3.5 and Redis 8 are on a private network. The browser uses Umbrel login by default. Only `/api/v1/*` goes directly to Dawarich for its own API authentication. Use HTTPS for mobile clients. Third-party map tiles and optional geocoding providers can receive location information.

Keep the complete app data directory and your Umbrel recovery information together. In addition to PostgreSQL, this includes uploaded files in `storage`, watched imports in `watched`, public assets, shared data and Redis. Umbrel derives a separate database password and Rails secret for this installation. The update replaces the old stock database password. To roll back, restore the **pre-update backup** with the corresponding package and Umbrel secrets. Do not run 0.30.8 against a migrated database.

[Upstream 1.26.0 notes](https://github.com/Freika/dawarich/releases/tag/1.26.0) · [Upgrade guide](https://dawarich.app/docs/self-hosting/updating/) · [Dawarich for iOS](https://dawarich.app/docs/dawarich-for-ios/) · [Store issue #373](https://github.com/dennysubke/dennys-umbrel-app-store/issues/373)
