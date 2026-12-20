# listmonk on Umbrel

[Official site](https://listmonk.app/) · [Documentation](https://listmonk.app/docs/) · [Upstream v6.2.0](https://github.com/knadh/listmonk/releases/tag/v6.2.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Manage mailing lists, design newsletters and schedule deliveries. This community package includes listmonk and PostgreSQL 17 for AMD64 and ARM64. No separate database app is required.

## First sign-in

1. Install **listmonk** from Denny's community store and open it from the Umbrel home screen. The default address is [https://umbrel.local:18521/admin](https://umbrel.local:18521/admin). Use the hostname of your Umbrel if it differs.
2. Sign in to Umbrel if prompted, then sign in to listmonk as `admin`. Copy the password from **Default credentials** in Umbrel. Only the initial installation uses this password.
3. In your profile, replace the placeholder email with a working address and change your password. Store it separately. Umbrel continues to display the original password.
4. Under **Settings → General**, set the site name, sender address and Root URL. Use an address authorized by your email provider, such as `Field Notes <news@example.org>`.
5. Under **Settings → SMTP**, replace the placeholder server with your provider's host, port, authentication and TLS settings. Send a test email and save your changes. The package includes no delivery service.
6. Review the example lists, subscribers and draft that ship with listmonk. Create a public list with double opt-in, subscribe with your own address and verify the confirmation and unsubscribe links before inviting readers.

## Reader access

The initial Root URL points to the local HTTPS address. To send outside your network, use a public HTTPS hostname that routes to the Umbrel app proxy. Change **Root URL** to that origin, for example `https://news.example.org`, without `/admin`. Update the value if the device hostname changes. Check the signup form from outside your network while signed out of Umbrel. The package does not publish a domain or configure your router.

| Paths | Access |
| --- | --- |
| `/admin`, private API and other routes | Umbrel login by default, plus listmonk's own authentication for administration |
| `/subscription/*`, `/api/public/*`, `/public/*` | Reader signup, confirmation, preferences, unsubscribe and page assets |
| `/archive`, `/archive/*`, `/archive.xml` | Published archive and RSS when enabled |
| `/uploads/*`, `/campaign/*`, `/link/*` | Newsletter media, browser views and tracking links |

Anyone who can reach the app can request the reader paths without an Umbrel account. Treat uploaded files as public and personal subscription links as sensitive. Review tracking in **Settings → Privacy**. Private API clients and inbound bounce webhooks need separate access planning. Keep the administration interface protected.

## Storage and updates

- `data/postgres` holds subscriber data, campaign content, settings and SMTP credentials. The app connects as a dedicated database owner without cluster administrator privileges.
- `data/uploads` holds local media. Keep the default filesystem directory `uploads` and URI `/uploads`.
- Back up both directories together with the app stopped before upgrading. Keep backups private. The database passwords come from the Umbrel device seed.
- On startup, the setup job runs the upstream idempotent installer and migrations. A second job sets the initial URL and inert mail settings only on a fresh database. Subsequent starts preserve changes made in listmonk. The web service runs without the initial administrator password in its environment.

The app proxy is the only service connected to Umbrel's shared network. The database stays on a private internal network. Both runtime images are pinned to multi-platform digests. Upstream listmonk is licensed under [AGPL-3.0](https://github.com/knadh/listmonk/blob/v6.2.0/LICENSE).
