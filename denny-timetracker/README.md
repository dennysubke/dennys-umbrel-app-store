# TimeTracker on Umbrel

[TimeTracker](https://timetracker.drytrix.com) records project hours, tracks budgets and creates invoices. The app includes PostgreSQL. You can start tracking time without an external account or API key.

## First sign-in

1. Open TimeTracker in Umbrel. Trust your Umbrel HTTPS certificate on each device. The usual address is [https://umbrel.local:28424](https://umbrel.local:28424). Keep **Require Umbrel login** enabled, especially during setup.
2. Finish the setup wizard. Choose **Focus mode** for solo work or **A team or agency** for planning and approvals. Check the time zone, currency and rounding rules. Leave self-registration disabled for a private workspace.
3. Sign in as `admin` with the app password shown by Umbrel. Enter it again under **Current Password**, set your own password and save it. Umbrel continues to show the original password. Use your new one for future sign-ins.
4. Create a client under **Clients**. In **Projects**, add a project for that client, mark it billable and set an hourly rate. Start the timer from the dashboard. Stop it when you finish or enter hours manually.
5. Check the entries in **Reports**. In **Invoices**, create a draft for the client and add the hours you want to bill. Review the company details, rates and tax settings before sending a PDF.

Change the reporting time zone in TimeTracker. The **TZ** option in Umbrel controls the server clock for scheduled jobs. Use a time zone such as `Europe/Berlin`.

## Access and services

The Umbrel login protects all routes, including the API, client portal and shared links. Anyone you invite also needs access through Umbrel. External tools, callbacks and public links that cannot pass this login will not work directly. Keep administrator credentials private.

TimeTracker can check GitHub for newer versions. Install updates through the Community Store. The package disables the anonymous usage census, even when the wizard shows a checked box. Email, calendar sync, payment processing and other external integrations require separate configuration and can send data to the selected providers. The optional Peppol Bridge, MCP server and local AI model are not bundled.

## Storage and recovery

Stop the app before copying its entire `data` directory to a protected location. Keep a separate copy of your Umbrel recovery information. The database password, session secret and encryption key for selected integration settings are derived from Umbrel. A new Umbrel identity generates different keys. Store a database export as well before major upgrades.

| Directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 16 data, including users, time entries, projects and invoices |
| `data/timetracker` | Setup state, uploaded files and built-in backups |
| `data/uploads` | Company logos and invoice template images |
| `data/instance` | Application instance files |
| `data/logs` | Rotating application logs |

To restore on the same Umbrel, stop the app, preserve the current files and restore the complete backup with its ownership and permissions intact. Start the same package version and verify sign-in, a time report and an attachment. Use the password saved in the restored account. An export stored on the same device cannot protect against device loss.

## Package details

The [TimeTracker 5.25.0 image](https://github.com/DRYTRIX/TimeTracker/releases/tag/v5.25.0) and PostgreSQL 16.16 are pinned to multi-platform digests for AMD64 and ARM64. Only the proxy joins Umbrel's shared network. The database stays on an internal network. The web service runs as UID and GID 1000 with a read-only root filesystem. The Gunicorn startup hook gives TimeTracker its own session cookies and sets the initial password on the empty local admin account before serving requests. Restarts preserve password changes.

The same hook handles two compatibility issues in version 5.25.0. It converts calendar bounds to the application's local time before comparing them with a running timer. It also waits for Chart.js before drawing the two summary charts. Check these workarounds against the next upstream release.

The [clock icon](https://github.com/DRYTRIX/TimeTracker/blob/v5.25.0/app/static/images/timetracker-logo.svg) comes from DRYTRIX. The catalog version extends its background gradient to the edges. See the [upstream source](https://github.com/DRYTRIX/TimeTracker/tree/v5.25.0) and [GPL-3.0 license](LICENSE).
