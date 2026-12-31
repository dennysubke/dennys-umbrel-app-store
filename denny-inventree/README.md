# InvenTree on Umbrel

An inventory manager for parts, stock locations and build orders

[InvenTree](https://inventree.org/) connects component records, suppliers, stock movements and assemblies. This package runs the [official 1.8.0 image](https://hub.docker.com/r/inventree/inventree/tags?name=1.8.0) on AMD64 and ARM64.

## First use

1. Open InvenTree from the dashboard. The first start takes a few minutes while the server prepares PostgreSQL and collects the files for the web interface. Use the HTTPS hostname assigned to your device, normally [umbrel.local](https://umbrel.local:8497). If needed, trust your Umbrel certificate on the client through **Settings → Advanced settings** in umbrelOS.
2. Sign in as **admin** with the password in InvenTree’s Umbrel app details. Change the password and replace `admin@example.invalid` with your own address. The initial password displayed by Umbrel stays the same after you change it in InvenTree. A restart preserves your new password.
3. Create a stock location such as **Workshop → Drawer 3**. Add a part with a description, then add a stock item with the quantity in that drawer. You can now check how many units are available before creating a build order.

## Access and services

Keep **Require Umbrel login** on. Umbrel handles HTTPS on port 8497. Use the dashboard hostname consistently. InvenTree derives its allowed host and trusted origin from that address. An IP address, a separate domain or an InvenTree API token alone may be insufficient. The browser is the supported entry point for this package.

The app services use dedicated networks. Caddy serves the interface assets and checks each media request with InvenTree before returning an attachment. The upload limit at Caddy is 100 MB. InvenTree can impose a smaller limit. PostgreSQL and Redis share a private network with the server and worker. The server and worker can reach the internet for features such as currency exchange rates. Third-party plugins are disabled.

## Optional settings

The server and worker use UTC by default. You can set an IANA time zone such as `Europe/Berlin` in the app settings on Umbrel.

Email is off until you provide an SMTP server and a sender address. This package uses STARTTLS on port 587 by default. Enter the port, username, app password and sender address supplied by your mail provider. Confirm delivery before relying on password reset emails. An email configuration warning is expected when you run without SMTP.

## Backups and upgrades

- `data/postgres/pgdata` contains the PostgreSQL 17 database with users, inventory, orders and settings.
- `data/app` contains uploads, generated keys, configuration, reports and collected static files.
- `data/redis` persists the Redis cache and background task queue.
- Stop the app before a manual filesystem backup. Save all three directories together with your Umbrel recovery material. The database password depends on the Umbrel app seed. Protect backups as you would the original data.
- On startup the server runs the upstream migration and static collection tasks before accepting requests. It creates the initial administrator only when the user table is empty. The worker starts once the server passes its health check. Update through the Community Store and back up first.

[Documentation](https://docs.inventree.org/en/stable/) · [Release notes](https://github.com/inventree/InvenTree/releases/tag/1.8.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
