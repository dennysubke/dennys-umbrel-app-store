# Matomo on Umbrel

[Matomo](https://matomo.org/) shows how people find your website, which pages they read and whether they complete goals such as a signup. This community package runs Matomo 6.0.1 and MariaDB 11.8.10 on AMD64 and ARM64. It includes a worker for [automatic report archiving](https://matomo.org/docs/setup-auto-archiving/).

## First visit

1. Install **Matomo** from Denny's community store. Open it from Umbrel over HTTPS, usually at [https://umbrel.local:18522](https://umbrel.local:18522). Use the host name on your Umbrel certificate if it differs.
2. Sign in to Umbrel and complete the [Matomo wizard](https://matomo.org/docs/installation/) within [72 hours of opening it](https://matomo.org/faq/how-to-install/manage-secure-access-to-the-matomo-installer/). Finish setup before sharing access. The health check only reads the static tracker and leaves the setup timer untouched.
3. On **Database Setup**, keep the prefilled values. The host is `db`, the login and database are both `matomo`, the prefix is `matomo_` and the engine is MariaDB. Leave the masked password unchanged. The installer uses a private password derived by Umbrel.
4. Choose a unique **Superuser** login and password and enter your email. Save these separately. Matomo has its own login, and this package has no preset administrator or mail relay.
5. Enter the name, URL and time zone of the site you want to measure. Copy the JavaScript snippet, review the privacy defaults and finish setup. Configure outbound mail in Matomo if you want password resets or scheduled email reports.

## Connecting a website

For a local site, each visitor's browser needs to reach your Umbrel and trust its certificate. Add the generated snippet to the pages you want to measure. Review cookie, consent, IP masking and retention settings before collecting data.

For a public site, use a dedicated HTTPS hostname such as `stats.example.org`. Configure your reverse proxy to reach the Umbrel app over HTTPS on port 18522 with the correct local host name and trusted certificate. Forward only the two paths below, preserving query strings, request bodies and preflight requests. In the generated snippet, change the base URL to `https://stats.example.org/` and keep your site ID. The package does not publish a domain or open router ports.

| Path | Access through the Umbrel app proxy |
| --- | --- |
| `/matomo.js` | Visitors can load the standard tracking script without signing in |
| `/matomo.php` | Visitors can submit tracking requests without signing in |
| All other paths | Umbrel login required by default, including setup, reports, the reporting API and Tag Manager containers |

Keep the administration interface private. The public paths accept traffic from anyone who can reach them. Apply rate limits at the public proxy and review how it forwards client addresses. Additional proxies can affect location and unique visitor reports. Never embed an API token in client-side tracking code.

To [check tracking](https://matomo.org/faq/reports/check-matomo-is-tracking/), visit a tracked page in a separate browser signed out of Umbrel. Look for the script and collection request in the network panel, then open **Visitors → Visits Log** and select today. Check the site ID, certificate, reachability, consent settings and content blockers if no visit appears.

## Data and maintenance

- `data/mysql` holds the sites, users, events and reports. The database is on a private internal network and has no published port.
- `data/matomo` holds the web files, local settings, plugins, logos and generated trackers. Keep `config/config.ini.php` private. It contains credentials and the installation salt.
- Stop the app and back up both directories together before updating. Keep the matching Umbrel recovery information safe. Restore both directories from the same backup.
- Update Matomo through Umbrel. The launcher checks the image manifest, refreshes the bundled files when it changes and runs Matomo's database migration command for completed installations. The separate worker runs `core:archive` after setup and then waits an hour between successful runs. Failed runs retry after five minutes.

[Upstream source and license](https://github.com/matomo-org/matomo/tree/6.0.1) · [Official Docker image](https://hub.docker.com/_/matomo) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
