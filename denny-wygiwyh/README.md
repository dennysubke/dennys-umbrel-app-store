# WYGIWYH on Umbrel

A multi-currency tracker for income, expenses and investments

## Set up the first account

1. Trust the Umbrel HTTPS certificate on your device. Launch WYGIWYH from Umbrel and leave **Require Umbrel login** on. Use the local hostname from the launcher. The app expects the name on the certificate.
2. Enter **owner@wygiwyh.invalid** and the initial password shown by Umbrel. The address identifies the local administrator. It has no mailbox.
3. Choose **Edit profile** or go to **Management → Users** and select the pencil beside your account. Replace the email address, enter a new password twice and click **Update**. Save both credentials and sign back in. Umbrel continues to show the original credentials. The app creates an owner only when the user table is empty.
4. In **Settings**, choose your language, time zone and number format. Under **Management → Currencies**, create a currency such as EUR with two decimal places. Under **Management → Accounts**, add a checking account in that currency.

## Record your first month

Use the yellow **+** button to enter income or an expense. The payment date tells you when money moved. The reference month determines which monthly total includes the payment. For example, a card purchase made in December can appear on the January statement. Mark future bills as unpaid to distinguish planned payments from completed ones.

Mark a savings account as an **Asset account** to count it towards net worth while keeping its balance separate from monthly spending. The investment charts break down holdings by asset class and currency.

For a statement, go to **Management → Import** and select or create an import profile. Start with a few rows. Check the dates, decimal separators, signs and destination account before importing the rest. The background worker processes CSV, Excel and QIF files. Rules can assign categories and tags automatically.

## Access and external services

The Umbrel HTTPS proxy listens on port **28429**. WYGIWYH has its own sign-in behind the proxy. Its session and CSRF cookies have app-specific names. The Umbrel login also applies to the API and shared links. A token alone may be insufficient for an external client. Avoid sharing your Umbrel credentials.

Bank sync and automatic exchange rates are unconfigured. If you enable either service, the selected provider receives requests from your installation. The app's GitHub update check is off. Install updates from the Community Store. The demo account, MCP server and OIDC login are disabled.

Umbrel app settings control **SESSION_EXPIRY_TIME** in seconds (86400 by default) and **TZ** for background tasks (UTC by default). Your personal time zone is set separately in WYGIWYH.

## Export and restore

Administrators can use **Management → Export and Restore** to download selected records as CSV files inside a ZIP. Keep exports private. Some options include other users' data or provider keys. Back up the entire app to preserve receipts and the database together.

| Directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 15 database, users, settings and job queue |
| `data/attachments` | Transaction receipts and shared expense attachments |
| `data/imports` | Statements waiting for processing |
| `data/cache` | Shared Django cache, excluded from Umbrel backups |

Use Umbrel backups for recovery. Before a manual filesystem copy, let pending imports finish and stop the app. Preserve the Umbrel recovery information used to derive the database credentials and Django secret. Protect backups as carefully as the original financial records.

## Package details

The web process migrates the database before serving requests. The Procrastinate worker starts when the login page responds. Both use the same upstream image and share attachments, pending imports and cache data. PostgreSQL runs on a private network. The application role owns its database and has no cluster administrator privileges. All three services run as UID and GID 1000 with read-only root filesystems. Only the proxy joins Umbrel's shared network.

[WYGIWYH 0.29.1](https://github.com/eitchtee/WYGIWYH/tree/0.29.1) by eitchtee and contributors · [Project wiki](https://github.com/eitchtee/WYGIWYH/wiki) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

See [NOTICE](NOTICE) and [AGPL-3.0](LICENSE) for source and artwork credits. The package uses the published image with [Umbrel cookie settings](umbrel_settings.py) and a first-run command in [Docker Compose](docker-compose.yml).
