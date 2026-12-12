# Deft on Umbrel

A shared workspace for team chat, tasks and AI agents

[Deft 0.3.0-preview.168](https://github.com/Maneek21/Deft/releases/tag/v0.3.0-preview.168) is an **alpha release** for evaluation. Start with two CPU cores and 4 GB of RAM for a small workspace. Allow extra space for image layers, the build cache, your files and backups. The first ARM64 installation downloads native packages and can take several minutes.

## Create the workspace

1. Open Deft from the umbrelOS 2 dashboard. Use the local HTTPS address shown by Umbrel, typically `https://umbrel.local:8960`. Trust Umbrel’s local certificate and use the same hostname on every device.
2. Choose **Sign up** and enter your name, email, password and workspace name. The first account owns the workspace. Umbrel protects the launch page and the signup form and API. There is no shared default password.
3. Choose **Skip for now** to use chat, tasks, the wiki, calendar and Drive without a model provider. Try posting a message in **general** and creating a project under **Tasks**.
4. In **Settings → People**, invite each teammate and send their private invitation link directly. Deft does not send email. After accepting the invitation, they can bookmark `https://umbrel.local:8960/login` and use their own Deft accounts. They need access to your network and a trusted Umbrel certificate. Keep your Umbrel credentials private.

Each installation hosts one workspace. Save the owner password in a password manager. An administrator can issue recovery links for members. Consider appointing a second trusted administrator before you need one.

## Optional AI and connections

Use **Settings → AI configuration** to set up a provider. You can also set **OLLAMA_URL** in the Umbrel app settings to the base URL of a trusted Ollama service on your network. Use an address the container can reach. Inside the container, `localhost` points to Deft itself.

Defty can suggest tasks for review. A personal MCP client acts with the access you grant it as your user. Review those permissions before connecting. A local client must be able to resolve your Umbrel hostname and trust its certificate. Hosted clients generally cannot reach a local-only address. External model providers can receive the context of your requests. Deft install pings and Next.js telemetry are disabled.

## Storage and updates

Back up the complete Umbrel app and keep your Umbrel recovery material private. The database is in `data/postgres` and local attachments are in `data/uploads`. Restore these together from the same backup with the original Umbrel secrets. Moving the files alone to a different seed changes the encryption key and database password. Before upgrading, make a backup that lets you return to the previous version and its data.

New installations run Deft’s empty-database check, initialize the schema and install the platform templates. Later starts use the migration ledger. If a partial initialization left tables without a ledger, startup stops to protect the existing data. Inspect the Deft and database logs before restoring your backup. The package never resets a workspace or installs demo data.

## Packaging

| Component | How it runs |
| --- | --- |
| Deft | AMD64 uses the published image pinned by digest. ARM64 reuses the same portable Next.js build and application code, then installs native dependencies from the frozen lockfile. Both run as UID 1000. |
| PostgreSQL | The exact pgvector image from the release runs on an internal network. No database port is published. |
| HTTPS and live editing | Umbrel provides HTTPS on port 8960. Caddy routes the UI, API, Socket.IO, collaborative documents and OAuth requests to the right internal service. |

The supported address is the Umbrel LAN HTTPS hostname. The web client and invitation links use that address. The app does not set up a public domain or tunnel.

## Corresponding source

Deft is copyright © 2026 Maneek Mohan and Deft contributors, licensed under AGPL-3.0-only. Download the [complete upstream source archive](https://github.com/Maneek21/Deft/archive/053ac57303f65251d71f1856b514dcf811f53e0c.tar.gz) and use the files in this directory for the Umbrel build.

On 12 December 2026 the Umbrel package added [one change to the worker schedule](hooks/build/fix-schedule.mjs) under the same license. Running `node /path/to/denny-deft/hooks/build/fix-schedule.mjs` from the extracted upstream root reproduces the modified source. The repair job for App Runs is scheduled only when the feature is enabled. Upstream otherwise retries the job every minute on a default installation. The script checks the original file hash so a new release requires review.

The [Dockerfile](hooks/build/Dockerfile) applies this change automatically. Build from this directory with `docker build -t deft-umbrel ./hooks/build`. For a full installation, add [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store) through Umbrel and install Deft. The [Compose file](docker-compose.yml), [environment setup](exports.sh), [storage hook](hooks/pre-start), [startup script](hooks/build/start.sh) and [proxy configuration](hooks/Caddyfile) are included here.

[Exact upstream source](https://github.com/Maneek21/Deft/tree/053ac57303f65251d71f1856b514dcf811f53e0c) · [AGPL-3.0-only](https://github.com/Maneek21/Deft/blob/053ac57303f65251d71f1856b514dcf811f53e0c/LICENSE) · [Self-hosting guide](https://github.com/Maneek21/Deft/blob/v0.3.0-preview.168/docs/self-hosting.md) · [Report a package issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
