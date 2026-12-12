# Paymenter on Umbrel

A billing and support portal for hosting providers

## First sign-in

Open **Paymenter** from the dashboard on umbrelOS 2.0 or later. Use Umbrel’s HTTPS address and follow its certificate setup on each device. The first start prepares the database and billing fields. Sign in as `admin@paymenter.local` with the password under **Default credentials** in Umbrel. This opens the administration panel at `/admin`.

1. Open **Users**, edit the initial account and set a working email address and a new password. Umbrel continues to display the original credentials.
2. In **Settings**, enter your company name, time zone and system email address. Configure SMTP under **Mail**, enable email delivery and send a test message. Password resets need working mail.
3. Choose your currency and invoice settings before taking orders. Create a category and a product with a price and billing cycle. Check the storefront at the same address without `/admin`.
4. Add customers under **Users** or allow self-registration by clearing **Disable User Registration** under **Settings → Other**.

## Access and integrations

Paymenter manages its own accounts. Anyone who can reach port 8956 can see the storefront and sign-in page. Self-registration starts disabled. Customers do not need access to the Umbrel dashboard.

The local HTTPS address works on your network. To accept payments from outside it, use a public HTTPS address, set **Settings → General → App URL** to that origin without `/admin`, and follow the [gateway setup guide](https://paymenter.org/docs/guides/gateways/). Make sure the provider can reach its callback URL. Test in the provider’s sandbox before taking live payments. A custom App URL is preserved across restarts and must also be reachable from your own devices.

Paymenter can provision hosting services through extensions. Only install extensions you trust. Hosting servers, payment providers and outgoing email require separate configuration.

## Storage and maintenance

Back up the entire app with Umbrel before updating or moving it. Keep the backup private. Restore the database and encryption key together. Losing `data/var/.env` can make saved credentials unreadable.

| Directory | Contents |
| --- | --- |
| `data/mariadb` | Accounts, settings, orders, invoices and tickets |
| `data/redis` | Persistent job queue, cache and sessions |
| `data/var` | Laravel encryption key |
| `data/storage` | Uploads, attachments, generated documents, OAuth keys and logs |
| `data/themes` and `data/extensions` | Themes and integrations |

Update through Umbrel. Bundled themes and extensions refresh on startup, so give custom additions their own names. Changing or deleting the initial administrator does not reset its password or create a replacement on restart.

The package uses the upstream [Paymenter 1.6.1 image](https://github.com/Paymenter/Paymenter/pkgs/container/paymenter), MariaDB 11.8.10 and Redis 7.4.12. All three are pinned by multi-architecture digest for Linux AMD64 and ARM64. Only the web service has outbound access. The database and Redis stay on an internal network. Paymenter’s scheduler and queue worker run inside the web container. Scheduled telemetry is disabled.

[Source and MIT license](https://github.com/Paymenter/Paymenter/tree/v1.6.1) · [Documentation](https://paymenter.org/docs/installation/docker) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
