# EV Trip Log on Umbrel

**This project is an unofficial community tool and is not affiliated with, endorsed by, or supported by the official TeslaMate project.**

EV Trip Log installs the [upstream vehicle logger and Grafana dashboards](https://github.com/teslamate-org/teslamate/releases/tag/v4.5.0) directly from their publishers. Use it with a Tesla account that has access to your vehicle. The package has its own name and icon and does not rebuild or mirror the application.

## Connect your car

1. Install **EV Trip Log** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Keep **Require Umbrel login** on. Trust the local certificate on your device and open the app from Umbrel over HTTPS. The usual address is [https://umbrel.local:18527](https://umbrel.local:18527).
2. Follow the [token guide](https://docs.teslamate.org/docs/installation/tokens/) linked from the sign-in form. Enter the **Access Token** and **Refresh Token** on your own Umbrel. Only use tokens for the same account. Keep both out of messages, support requests and screenshots.
3. Choose **Settings** to set your units and language. Name a location under **Geo-Fences** and enter its tariff to calculate charging costs. Leave the logger running to collect new trips.
4. Open **Dashboards** and choose a report. Sign in to Grafana as **admin** with the password in Umbrel’s **Default credentials** for this app. You can change that password in Grafana. Umbrel continues to display the original password.

Both services share one address. **Settings → URLs** is initialized automatically. If you rename your Umbrel, update **Web App** to your new local HTTPS address including the app port and **Dashboards** to that address followed by `/grafana`. Use the local hostname from Umbrel so the certificate and live connection match.

## Import existing trips

Back up the app before using the [TeslaFi importer](https://docs.teslamate.org/docs/import/teslafi/). Put the monthly CSV exports for one vehicle in a dedicated folder in Umbrel Files. Select that folder under **EV Trip Log → Settings → TeslaFi import**. The app reads the folder without write access. While matching files are present, the app starts in import mode and live recording pauses.

Open the app, choose the time zone of the original exports, and start the import. Check for skipped rows. When it finishes, disconnect the folder in Umbrel’s app settings. If you move the CSVs out of the folder instead, restart the app. Keep the originals in a safe place.

## Privacy and storage

The logger relies on Umbrel authentication. Use a trusted network and keep the port private. The app contacts Tesla to retrieve telemetry. Coordinates may also reach address lookup services. Map tiles and terrain data are fetched from external providers. Location history, the vehicle identifier and charging records are sensitive.

The logger encrypts API tokens with a separate key derived from this Umbrel installation. Grafana reads selected trip and settings tables through a dedicated database role. It cannot read the private tokens table. PostgreSQL and the password-protected MQTT broker have no published ports. The broker serves this app internally. It does not expose a Home Assistant endpoint on the LAN.

Stop the app before copying or restoring its entire `data` directory. Keep ownership and permissions intact. The `postgres` folder holds vehicle history and encrypted tokens, `grafana` holds preferences and dashboards, and `mosquitto` holds broker state. Preserve the Umbrel recovery material separately. Restoring files to a different Umbrel seed changes database credentials and encryption keys. Use the [upstream backup and restore guide](https://docs.teslamate.org/docs/maintenance/backup/) for migrations and be prepared to reconnect the account. In this package, the database is `evlog` and its owner is `postgres`.

The package pins multi-platform images for AMD64 and ARM64. It uses PostgreSQL 18, Eclipse Mosquitto and Caddy alongside the two upstream images. Only the Umbrel app proxy accepts incoming browser traffic. Two setup containers run on the private database network at startup. The first runs the upstream migrations, including the earthdistance extension. The second grants separate logger and dashboard permissions and initializes blank URLs. Neither long-running app has database administrator rights.

[Upstream source and notices](https://github.com/teslamate-org/teslamate/tree/v4.5.0) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-ev-trip-log) · [Report a package issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
