# Initiative on Umbrel

A team workspace for projects, documents and shared calendars

Open Initiative from the Umbrel dashboard. Choose **Sign in**, then **Sign up** on the first-account screen. This account owns the server. Create it before giving anyone else the address. Initiative asks for your date of birth once during first sign-in to check age limits. Create a community, add an initiative to it, then create a project and invite your team. You can copy an invitation link without setting up email. For sign-in codes and password resets, configure SMTP under **Settings → Platform → Email**.

## Connecting your devices

Use the HTTPS address opened by Umbrel, including port `8179`. Trust your Umbrel’s local certificate authority on devices using its local address. If you publish Initiative under your own domain, set **APP_URL** in the Umbrel app settings to the full public HTTPS origin. Forward WebSocket connections through your reverse proxy for live updates and collaborative editing. Choose the hostname before enrolling passkeys, which are tied to the domain.

## Backups

The app data folder holds PostgreSQL in `data/postgres` and uploaded files in `data/uploads`. Umbrel derives a separate database password and Initiative encryption key from the installation’s seed. A manual migration needs the original key to read encrypted data. Keep the original credentials with a protected backup. For a manual filesystem copy, stop the app before copying both directories. For a running database, the upstream backup guide explains how to export its databases and roles together.

[Initiative](https://github.com/beyonders-studio/initiative) · [User guide](https://beyonders-studio.github.io/initiative/) · [Backup and restore guide](https://github.com/beyonders-studio/initiative/blob/v0.82.0/docs/en/running-a-server/backups-and-updates.md)
