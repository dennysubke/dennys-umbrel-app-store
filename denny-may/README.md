# May on Umbrel

[May 0.51.0](https://github.com/dannymcc/may/tree/v0.51.0) is a vehicle logbook for fuel, charging, costs and maintenance. It runs on 64-bit Intel, AMD and ARM devices with umbrelOS 2.0 or later. No other Umbrel app or external database is required.

## Getting started

1. Open **May** from Umbrel over HTTPS on port **18284**. Sign in as **admin** with the password listed under **Default credentials** in Umbrel.
2. Go to **Settings → Account & Security**. Replace the placeholder email address and change your password. Umbrel continues to display the original password after you change it. Email recovery requires an email provider.
3. Choose your language, currency and units under **Settings → Units & Values**. Add a vehicle and enter your first fuel or charging record. A second full fill-up gives May a starting point for consumption figures.
4. To share a vehicle, use **Account & Security → Manage Users** to create an account for each driver. Share the vehicle or create a garage and assign its members. Self-registration starts disabled. May remembers any change to this setting.

## Access and integrations

May handles sign-in itself, so drivers can use their own accounts without your Umbrel password. The web service is reachable through the Umbrel proxy on a dedicated Docker network. Keep the installation on a trusted network. Only share vehicle data with people you trust.

For API clients and Home Assistant, generate an API key in May and use the same HTTPS address as your browser. Open [the API documentation](https://github.com/dannymcc/may#-api) or visit `/api/docs` while signed in. Treat calendar subscription URLs as credentials. The device running your client needs to trust your Umbrel certificate.

May loads Chart.js from jsDelivr for charts and can check GitHub for updates. Online lookups and notification providers require network access. The upstream restriction on private network webhook destinations stays enabled. Install package updates through Umbrel.

## Storage and backup

| App data | Contents |
| --- | --- |
| `data/may.db` | Accounts, vehicles, settings, trips and service records |
| `data/uploads/` | Vehicle photos, receipts and documents |
| `data/.secret_key` | Persistent key that signs browser sessions |

For a complete instance backup, stop May before copying the entire data directory, including hidden files. Restore it with the app stopped and keep ownership at UID and GID 1000. May also offers a full ZIP export for the signed-in user, including attachments. Use **Settings → Integrations → Import Data** to restore a May backup. Review garage memberships after importing. Keep backups private.

## Package details

The upstream multi-architecture image is pinned by digest. May runs as UID 1000 with a read-only root filesystem. The launcher runs migrations before starting Gunicorn and removes the initial password from the workers' environment. The HTTPS adapter uses distinct secure cookies and checks vehicle access for legacy upload links, including vehicles outside a garage.

[Upstream project](https://github.com/dannymcc/may) · [Changes in 0.51.0](https://github.com/dannymcc/may/blob/v0.51.0/CHANGELOG.md) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
