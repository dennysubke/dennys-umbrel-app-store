# Supabase on Umbrel

Supabase Self-Hosted 0.8.6 provides one local project. Open the app from Umbrel over HTTPS, then use the username `supabase` and the password displayed by Umbrel. The project URL is the same origin as Studio, normally `https://umbrel.local:53000`. The app uses the device's actual mDNS name.

## Updating from the 2025 release

Back up the stopped app, including its `volumes` directory and the Docker volume `denny-supabase_db-config` with its encryption key. Keep a separate logical database backup. Allow free space for another copy of the database, uploaded files and functions plus container images. Save local edits to exports and configuration before starting the update.

The update copies the stopped database, encryption configuration, objects and functions into `data/state`. It keeps PostgreSQL 15 for that database. New installations start on PostgreSQL 17. Missing database files or an absent legacy encryption key stop preparation. Preserve the old directory and Docker volume until you have verified your project and backups.

The old defaults were shared. Replace all API keys and saved database connections. Review access policies, accounts and customizations. Sign in again. Restore any custom mail and redirect settings through Umbrel. New user registration is disabled by default.

## Connecting a client

Use the project URL and publishable key from Studio. Keep secret and service-role keys server-side. Enable Row Level Security on exposed tables and create policies before sharing a key. The API routes use Supabase authorization independently of the Studio login. Keep the instance on a trusted network.

## Sources

Adapted from [Supabase Self-Hosted 0.8.6](https://github.com/supabase/supabase/tree/self-hosted/v0.8.6/docker) under [Apache 2.0](hooks/LICENSE). Original Umbrel package by Starfreck in [#7](https://github.com/dennysubke/dennys-umbrel-app-store/pull/7).
