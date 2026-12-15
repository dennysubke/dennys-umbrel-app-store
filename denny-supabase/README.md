# Supabase on Umbrel

This package runs one [Supabase Self-Hosted 0.8.6](https://github.com/supabase/supabase/releases/tag/self-hosted/v0.8.6) project on umbrelOS 2.0. It includes Studio, Postgres, Auth, REST, Realtime, Storage, image transformations, Edge Functions, Postgres Meta, Supavisor and the Envoy gateway.

## Open your project

1. Install Supabase and open it from the Umbrel dashboard. Use HTTPS and trust your Umbrel's certificate on each client device.
2. Sign in to Umbrel. When the browser asks for Studio credentials, enter `supabase` and the password displayed in the Supabase app details on Umbrel.
3. Create a table in **Table Editor**. Enable Row Level Security and define access policies before connecting clients.
4. Open **Connect** in Studio. Use the project URL and publishable key in your client. The URL is normally `https://umbrel.local:53000`. Replace the hostname with your device's actual local name if it differs.

Studio and the project APIs share one HTTPS origin. Clients use the origin without a trailing API path. Do not send the Studio password, a secret key or a service-role key to browsers or mobile clients. Keep the instance on a trusted network. Publishing the entire origin also publishes the Studio login.

## Before updating from the 2025 release

**Make a restorable backup before updating.** Stop the previous app and preserve the complete app directory, the Docker volume `denny-supabase_db-config` with its encryption key and your Umbrel backup. Keep a separate logical database backup. Save any local configuration edits. Leave free space for a second copy of the database, objects and functions plus container images. Both PostgreSQL images download, but only the matching one starts.

| Previous installation | After updating |
| --- | --- |
| `volumes/db/data` | `data/state/db` on PostgreSQL 15 |
| `db-config` Docker volume | `data/state/config`, including the existing Vault root key |
| `volumes/storage` | `data/state/storage` with the original storage namespace |
| `volumes/functions` | `data/state/functions` for user code. The packaged router runs separately |
| Shared credentials and manual hostname configuration | Device-specific credentials and automatic local HTTPS URL |

The first start copies the stopped project from read-only mounts and rotates the copied database's built-in role passwords over a private Unix socket. It resets the old database-wide JWT secret setting. The release includes database migrations with no automatic downgrade path. Keep the original data and backups until you have verified your project. The old copy is outside the movable data folder and still takes up disk space.

- Replace the old project URL and keys in every client, backend and integration. Sign in again. Replace old signed links and review accounts, policies and any stored credentials that used the shared defaults.
- Review your email settings, redirect destinations and signup policy. Custom edits to the old exports file, gateway and main function router do not carry over. Copy any custom logic into a user function and test it separately.
- Check at least one table, user login, private file, Vault secret and function before retiring a backup. If preparation reports a missing database or encryption key, restore the matching files from backup. Do not uninstall the app to troubleshoot.
- Fresh projects use PostgreSQL 17. Existing 15 clusters stay on the upstream 15 compatibility image. An upgrade to 17 is a separate database migration. See [Supabase's upgrade guide](https://supabase.com/docs/guides/self-hosting/postgres-upgrade-17). The upstream script assumes a standalone Compose installation and must not be run directly on the Umbrel directory.

## Accounts and email

Public registration is off initially. In **Authentication → Users**, add a user with email confirmation already completed for local testing. To deliver invitations, confirmations and recovery messages, enter your SMTP server, port, account, dedicated password, verified sender and sender name in the app settings on Umbrel. Set `GOTRUE_SITE_URL` to your client application and restrict `GOTRUE_URI_ALLOW_LIST` to trusted redirects. Set `GOTRUE_DISABLE_SIGNUP` to `false` only when ready to accept new users.

## API and storage

| Endpoint | Use |
| --- | --- |
| `/rest/v1/` | PostgREST for exposed tables and functions |
| `/auth/v1/` | User login, recovery and account management |
| `/realtime/v1/` | WebSocket channels and database changes |
| `/storage/v1/` | Objects, signed links and image transformations |
| `/functions/v1/` | JWT-checked Edge Functions |
| `/graphql/v1` | GraphQL after enabling the `pg_graphql` extension in Studio |

The gateway accepts publishable and secret API keys as well as the project's signed `anon` and `service_role` keys. It translates opaque keys into the corresponding internal HS256 credentials. The app does not enable asymmetric token signing. The database, connection pooler and management services stay on an app-specific Docker network, with no separate host ports.

Place a function in `data/state/functions/<name>/index.ts`, restart the app and call `/functions/v1/<name>`. A fresh install includes `hello`. Treat function code as trusted server code. Check user authorization inside the function whenever a publishable key alone should not grant access. Dependencies may require internet access on first use.

Back up the complete `data` folder together with the Umbrel system backup. The database and Vault configuration must stay together. The device seed is needed to reproduce the app credentials. Studio SQL snippets live in `data/state/snippets`. The optional Vector and Logflare stack is omitted. Use Umbrel's app logs for troubleshooting. The package does not mount the Docker socket.

## Packaging and verification

The [native tests](../.github/workflows/supabase.yml) exercise fresh installs and upgrades on AMD64 and ARM64. The upgrade fixture uses the previous PostgreSQL, Auth, REST, Storage, imgproxy, Realtime and Supavisor containers in isolation, with a test account, a Vault secret, a private object and a function. It never runs the previous unauthenticated Studio or host-level logging agent.

Runtime files come from [Supabase's Docker distribution](https://github.com/supabase/supabase/tree/self-hosted/v0.8.6/docker) under [Apache 2.0](runtime-0.8.6/LICENSE). The Umbrel adaptations include access log redaction, a local test function and the upgrade scripts. The pre-start hook imports the versioned assets from the local store checkout on upgrade and verifies their checksums. When updating these files, use a new release directory and regenerate the checksum list from inside it.

The original Umbrel package was contributed by Starfreck in [#7](https://github.com/dennysubke/dennys-umbrel-app-store/pull/7).
