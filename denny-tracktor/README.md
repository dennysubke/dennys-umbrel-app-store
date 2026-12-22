# Tracktor for Umbrel

Keep fuel receipts, charging sessions, repairs and inspection dates with the vehicle they belong to. Use **Reports** to compare fuel, maintenance and document costs. Filter by vehicle or export the records you need.

## Set up your garage

1. Open Tracktor from your Umbrel home screen. On a device named Umbrel the usual address is `https://umbrel.local:28391/`. Trust the Umbrel HTTPS certificate on each device and keep **Require Umbrel login** enabled.
2. Enter a username, enter your password twice and choose **Sign up**. Log in with those details. Tracktor closes registration after the first account. Save the login in your password manager.
3. Choose your language, currency and units in **Settings**. Select **Add Vehicle** on the dashboard and enter your current odometer reading.
4. Record a fill-up under **Fuel Logs**. Use **Maintenance** for service visits, **Compliance** for insurance and inspection records, and **Reminders** for upcoming dates.

## Notifications

In-app reminders work without an external service. For scheduled delivery, choose your time zone in Umbrel’s Tracktor settings, for example `Europe/Berlin`. Then configure email, Gotify or a webhook in Tracktor under **Settings**. Choose a provider you trust with vehicle and reminder details. No destination is configured on installation.

## Data and recovery

Stop Tracktor before making a manual copy of `data/tracktor/`. Back up the entire directory, including `tracktor.db`, any SQLite sidecar files and `uploads/`. Restore these together while the app is stopped. Protect backups because they include vehicle records and personal documents. Keep a fresh copy before upgrading.

Umbrel supplies a stable, app-specific key for saved provider credentials. Keep your Umbrel recovery information safe. A copy of the database alone does not include that key. For account recovery, see the [upstream recovery instructions](https://github.com/javedh-dev/tracktor/blob/2.2.0/docs/authentication.md#local-account-recovery).

## Package details

The official [Tracktor 2.2.0 image](https://github.com/javedh-dev/tracktor/pkgs/container/tracktor) supports AMD64 and ARM64. The server runs as UID and GID 1000 with a read-only root filesystem. Only the Umbrel gateway exposes the web interface. The package limits each request to 64 MiB. Individual upload forms may have lower limits.

[Tracktor](https://github.com/javedh-dev/tracktor) by Javed Hussain and contributors is distributed under the [MIT license](LICENSE.tracktor). The store icon uses the [upstream tractor](https://github.com/javedh-dev/tracktor/blob/2.2.0/docs/images/logo.svg) from [Lucide](LICENSE.lucide) on a full blue background. Gallery screenshots show the running app with sample records.

[Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues) or [contact the Tracktor project](https://github.com/javedh-dev/tracktor/issues).
