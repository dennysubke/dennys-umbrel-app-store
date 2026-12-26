# Tianji on Umbrel

A dashboard for website analytics, uptime and server health

## First login

1. Install Tianji from Denny’s Umbrel Community Store. Keep **Require Umbrel login** on. Allow a few minutes for PostgreSQL and the initial schema migrations.
2. Trust your Umbrel’s HTTPS certificate and open the app from the dashboard or at [https://umbrel.local:6685](https://umbrel.local:6685). Use your device’s local hostname if different.
3. After the Umbrel prompt, sign in to Tianji with the upstream initial credentials: username **admin**, password **admin**. Go directly to **Settings → Profile → Change Password** and set a unique password. Do not share access before changing it. Public registration is disabled.

## Start monitoring

Under **Monitor**, add an HTTP monitor for a URL you operate, set the interval and check its first response. Checks run from the app container; localhost is the container itself. Only monitor endpoints you have permission to check. Notification providers receive the details of alerts you configure. Raw socket checks may not work with the reduced container privileges.

Under **Website**, choose **Add Website**, enter a display name and a hostname without a protocol, then select **Create**. Copy the tracker snippet from the website detail view. Add it only to pages you control after addressing consent, retention and privacy obligations. Check the dashboard after a test visit.

## Network and privacy

The Umbrel proxy protects the dashboard, configuration and general APIs. For visitor analytics, exactly three paths are accessible without an Umbrel session: `/tracker.js`, `/api/website/send` and `/api/website/batch`. Anyone who can reach the app can fetch the tracker or submit events with a website ID. A website ID is not a secret. Do not use analytics as an authenticated audit log.

A local `.local` URL is not a public analytics endpoint. Each visitor’s browser must be able to resolve and reach the tracker and trust its certificate. Browser network policies and content blockers may prevent tracking. Do not forward the dashboard port or turn off Umbrel login. This configuration does not expose public status pages, push monitors or external reporting clients. The bundled reporter measures the Tianji container and has no access to the Docker socket. No external monitoring account is required.

Anonymous upstream telemetry, access logs, function workers and OpenAPI are disabled. The database is on a private network with no published port. This package does not include Redis-backed login rate limiting. Keep the Umbrel login enabled. See the [upstream documentation](https://tianji.dev/docs/intro) and [versioned installation settings](https://github.com/msgbyte/tianji/blob/v2.2.7/website/docs/install/environment.md).

## Backups and recovery

PostgreSQL 15 stores accounts, monitor configuration, history and analytics in `data/postgres/pgdata`. Keep the entire app data directory and your Umbrel recovery material private. Use Umbrel backups. For a manual filesystem backup, stop the app first and preserve ownership and permissions. Never copy a running database directory. Restore the matching data and installation secrets with the app stopped. Moving to a different Umbrel can require a database credential migration. Use a logical PostgreSQL dump and restore when changing major versions.
