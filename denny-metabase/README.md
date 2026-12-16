# Metabase on Umbrel

[Metabase Open Source](https://github.com/metabase/metabase/tree/v0.66.1.1) lets you explore tables, write SQL and collect the answers on dashboards. This package runs the upstream Metabase and PostgreSQL images on AMD64 and ARM64. It works without installing another Umbrel app.

## First use

1. Open Metabase from your Umbrel home screen. Trust the Umbrel local certificate on your device and sign in to Umbrel if prompted. The usual address is `https://umbrel.local:18289`. Allow a few minutes for database migrations on the first start.
2. Follow the setup wizard to create the Metabase administrator. Choose a separate password and keep it in your password manager. There are no preset Metabase credentials. Outgoing mail is optional.
3. Start with the sample database. Choose **New → Question**, pick **Orders** and count the rows by month. Save the chart and add it to a new dashboard.
4. To use your own data, go to **Admin → Databases** and add a supported source. Use a dedicated read-only login and the hostname or LAN address of the database server. Inside Metabase, `localhost` points to the app container.

## Access and settings

- Umbrel authentication covers the interface, setup wizard and API. Metabase checks its own permissions after Umbrel sign-in. Even public links and embeds require access through Umbrel. Keep your Umbrel password private.
- Local HTTPS uses the device’s advertised LAN name. Set `MB_SITE_URL` in Umbrel only if you already use a different HTTPS address. Enter the complete origin including the port. The setting controls generated links and does not publish a service.
- `JAVA_TIMEZONE` defaults to `Etc/UTC`. You can select an IANA zone such as `Europe/Berlin`. The Java heap can grow to 1.5 GiB. Allow additional memory for JVM overhead and PostgreSQL.
- Anonymous usage reporting and the built-in version check are disabled. Update the package through Umbrel. Use the bundled drivers. Files added inside the web container do not survive its replacement.

## Data and recovery

PostgreSQL 17 stores users, questions, dashboards, settings and connection details under `data/postgres`. Only Metabase can reach it over the private database network. The app uses a dedicated database owner without cluster administration rights. The included database is for Metabase's own state. Back up connected data sources separately.

Umbrel derives two database passwords and a separate key for [encrypting saved connection details](https://www.metabase.com/docs/latest/databases/encrypting-details-at-rest). Keep the original Umbrel recovery information with your protected backups. A new Umbrel seed produces different credentials and a different encryption key.

Before upgrading or uninstalling, make an Umbrel backup. For a manual filesystem copy, stop the app first and preserve ownership and permissions on its entire data directory. Restore to the matching PostgreSQL major version with the same Umbrel seed. For a move to a new seed, follow the upstream [backup guide](https://www.metabase.com/docs/latest/installation-and-operation/backing-up-metabase-application-data) and key rotation instructions while the original instance and key are still available.

## References

- [Metabase documentation](https://www.metabase.com/docs/latest/)
- [Metabase Docker image](https://hub.docker.com/r/metabase/metabase)
- [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-metabase) with the app icon and views from the upstream documentation
- [Report an Umbrel packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
