# Securo on Umbrel

A finance tracker for accounts, budgets and savings goals

## Get started

1. Install **Securo** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Give the first start a few minutes to prepare PostgreSQL. Open Securo from the Umbrel dashboard over HTTPS on port **8948**.
2. Select your language and currency. Enter your email address and a new password, then choose **Create Admin Account**. Save the password in your password manager. Email recovery needs a mail provider.
3. Add an account or start with the wallet that Securo creates for you. Import a CSV, OFX, QIF or CAMT statement, check the transactions and create rules for purchases you make often.
4. Choose a timezone under **Admin Settings** so that daily reports and recurring payments use the right dates.

Umbrel login protects the setup screen and the API. Public registration in Securo is disabled by default. You can create users from the admin panel and share a workspace with them. Keep your Umbrel password private. Use the same HTTPS hostname each time if you set up a passkey.

## Connected services

Manual entries and file imports work without a bank connection. To link a bank, open **Admin Settings → Bank connections** and configure a supported provider. Provider credentials and a separate agreement may be required. Check the provider’s redirect address requirements before enabling sync. A provider may decline a local address, and external services cannot reach callbacks behind Umbrel login.

Optional market data and benchmark lookups contact external services. The AI agent service and executable plugin runner are not included. See the [Securo documentation](https://docs.usesecuro.com/) for details.

## Backups and recovery

Use **Backups** in Securo to download a workspace archive before a major change. Keep a protected copy off the device. Use Umbrel’s full app backup to preserve server state too.

| Directory | Contents |
| --- | --- |
| `data/postgres` | Accounts, transactions, users and settings |
| `data/securo` | Attachments, saved workspace archives and scheduler state |
| `data/redis` | Background job queue and Redis state |

Umbrel derives the signing key and the PostgreSQL and Redis passwords separately from its installation seed. Preserve the matching Umbrel recovery material. Copying these folders to an unrelated installation with a different seed will change the credentials and can leave encrypted connections unreadable. Use a workspace export to move data between independent installations.

## Package details

The web app forwards API requests to FastAPI. PostgreSQL 16 with pgvector and Redis run on a private network. A single migration job updates the schema before the API, Celery worker and scheduler start. Only the Umbrel proxy serves the app. All four container images are pinned by digest for Linux AMD64 and ARM64.

The gallery uses Securo’s [app icon](https://github.com/securo-finance/securo/tree/v0.26.0/frontend/public) and [screenshots](https://github.com/securo-finance/securo/tree/v0.26.0/docs).

[Securo](https://usesecuro.com/) · [Release notes](https://github.com/securo-finance/securo/releases/tag/v0.26.0) · [Source and license](https://github.com/securo-finance/securo/tree/v0.26.0) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
