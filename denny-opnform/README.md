# OpnForm on Umbrel

Create forms in a browser and keep the answers on your Umbrel. This package runs [OpnForm 2.9.0](https://github.com/OpnForm/OpnForm/releases/tag/v2.9.0) on Linux AMD64 and ARM64.

## First form

1. Open OpnForm from Umbrel and trust the LAN HTTPS certificate on your device. Keep **Require Umbrel login** on. The first person to finish setup gets the first workspace.
2. Enter your name, email and a unique password. Save it before continuing. Outgoing mail, including password resets, is disabled until you set up SMTP.
3. Choose **Create Form**, add a few blocks and check the preview. Keep unfinished forms in draft. Publish the form and use **Share → Copy Link** to invite respondents.
4. Open the link in a private browser window on the same network to check it. Under **Submissions**, use **Export** to download a CSV or Excel file.

## Access and privacy

The default URL uses your Umbrel's LAN hostname and HTTPS port 28417. Respondents must be able to resolve this hostname, reach the device and trust its certificate. Installing this package does not publish an internet address.

The Umbrel login protects setup, account access, the dashboard and the management API. The public form pages, respondent API, temporary upload endpoint and supporting assets are reachable without an Umbrel account. Anyone who can reach the app can use those routes. A copied link to a public form can be forwarded. Keep the app on a trusted network and avoid sensitive data in form graphics. The default upstream upload limit is 50 MB per file.

OpnForm instance telemetry and external country lookups are disabled. The optional official template catalog contacts OpnForm. Integrations, SMTP and external media may send data to services you select. Some [features require a license](https://docs.opnform.com/deployment/self-hosted-license).

## Settings

- **Mail** — In the app settings on Umbrel, enter the SMTP host, port, username, app password and verified sender address. Set MAIL_MAILER to smtp, save and test delivery. The default array transport discards mail. Protect access to these settings.
- **Instance administration** — The first account manages its workspace. If you also need instance settings, enter that account's lowercase email in ADMIN_EMAILS. Only grant this to people you trust.
- **Templates** — Enable SHOW_OFFICIAL_TEMPLATES to browse the upstream catalog.
- **Custom URL** — For a separately configured HTTPS reverse proxy, follow the [upstream URL guide](https://docs.opnform.com/deployment/docker). Use Umbrel's advanced environment settings to set APP_URL and FRONT_URL for api, worker and scheduler, and NUXT_PUBLIC_APP_URL for client, to the same external origin without a trailing slash. Set NUXT_PUBLIC_API_BASE for client to that origin followed by /api. Keep NUXT_PRIVATE_API_BASE internal. Set up access controls and test private pages, public forms and uploaded assets before inviting people. Existing stored links may still use the old address.

## Storage and recovery

| App data path | Contents |
| --- | --- |
| data/postgres | PostgreSQL 16 accounts, workspaces, form definitions and answers |
| data/storage | Uploaded files, form images, Laravel storage and Passport keys |
| data/redis | Redis persistence for queued jobs, sessions and cache |

For a manual backup, stop OpnForm in Umbrel and copy all three directories together, preserving ownership and permissions. Keep a protected copy of your app settings and Umbrel recovery information. The Laravel key, JWT secret, client secret and database password are derived separately from your Umbrel seed. Restore the matching data and original secrets together on the same package version before starting the app. A CSV export covers answers only.

## Implementation and credits

The package uses five official images pinned by multi-platform digest. Nginx routes requests to Nuxt or PHP-FPM. PostgreSQL and Redis only join the internal database network. The non-root API startup script runs migrations once per launch, creates missing Passport keys on first use and builds a temporary Laravel cache. A queue worker processes submissions and a scheduler runs periodic tasks. The worker also listens on the country queue, which is idle with location lookups disabled.

The gallery uses the upstream [logo](https://github.com/OpnForm/OpnForm/blob/v2.9.0/client/public/img/logo.svg), [studio background](https://github.com/OpnForm/OpnForm/blob/v2.9.0/client/public/img/self-hosted/studio-background.webp) and [demo covers](https://github.com/OpnForm/OpnForm/tree/v2.9.0/client/public/img/live-demo/variants) with sample workshop forms. See [OpnForm licensing](https://github.com/OpnForm/OpnForm/blob/v2.9.0/LICENSE).

[Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [OpnForm documentation](https://docs.opnform.com/) · [Upstream issues](https://github.com/OpnForm/OpnForm/issues)
