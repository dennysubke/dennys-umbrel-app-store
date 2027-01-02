# MyFin Budget on Umbrel

## First use

1. Open **MyFin Budget** from your Umbrel dashboard. Use the HTTPS name supplied by Umbrel and trust the local Umbrel certificate authority on your device. Keep **Require Umbrel login** enabled.
2. Choose a language, theme and currency. Enter your username, email address and a unique password. Save the username and password securely. The wizard creates the first account. Subsequent registrations are disabled.
3. Sign in with your MyFin username. Open **Accounts** to add your first account. In **Transactions**, record a payment or paste rows from a statement using **Import transactions**. Confirm the date, amount and account before importing. No bank credentials are needed.
4. Open **Budgets** to plan a month, or link a savings account to a target in **Goals**. The gallery shows a fictional household. New installations start empty.

## Privacy and recovery

The Umbrel login protects both the web interface and its API. MyFin also requires its own login. The **Sign Up** and **Forgot your password?** controls can still appear in the upstream interface. This installation provides one local account and has no mail service for password resets. Store your credentials before entering real financial data.

The API and MySQL run on private Docker networks. Only the Umbrel proxy serves requests, on port 18900. The browser uses the same host for the app and `/api/`. The API has no public port. MCP connections and online price queries are disabled. You can enter investment values manually.

Use the backup option in **Profile** to download a JSON copy of your records. Keep exports encrypted and outside the app directory. Restoring a file replaces the records in the target account. For a full recovery, also keep an Umbrel backup and the corresponding recovery words. Stop the app before making a manual copy of its entire `data` directory. MySQL stores its files in `data/mysql/db`. Database passwords are derived from Umbrel secrets.

## Components

- [MyFin web 10.14.0](https://github.com/afaneca/myfin/releases/tag/10.14.0)
- [MyFin API 5.10.0](https://github.com/afaneca/myfin-api/releases/tag/5.10.0)
- [MySQL 8.4.13.1](https://hub.docker.com/_/mysql)

The Compose file pins each image to a multi-platform digest. The web container sets the API address in a temporary copy of the bundled files. The API applies its own migrations after MySQL accepts an authenticated query.
