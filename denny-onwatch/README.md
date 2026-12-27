# onWatch on Umbrel

A dashboard for AI usage limits, reset times and costs

## First sign-in

1. Install **onWatch** from Denny’s Umbrel Community Store. Keep **Require Umbrel login** enabled. Trust your Umbrel’s local HTTPS certificate and open the app from the dashboard or at [https://umbrel.local:9211](https://umbrel.local:9211). If you renamed your device, use its local hostname.
2. Sign in to onWatch as **admin** with the initial password shown by Umbrel for this app. If you change it in onWatch, use the new password on subsequent visits. The stored password takes precedence after a restart.
3. Open **Settings → Providers → Not configured**. For OpenRouter, click the gear next to **OpenRouter**, enter your API key and choose **Save**. Restart the app from Umbrel if prompted. Check **Telemetry** and **Dashboard** for that provider. Allow a polling interval for the first reading.

The first dashboard can be empty. Choose the key whose usage you want to monitor. OpenRouter reports key usage and limits. Other providers may expose different balances, windows or reset times. History builds up as onWatch runs. Set warning and critical thresholds under **Settings → Notifications** and configure a delivery channel if you want alerts.

## Provider accounts

Credentials are separate from Umbrel login. The package does not read Hermes, Murmur, browser sessions or credentials on another machine. It contacts configured providers to obtain usage. Accounts, plans and API credits are supplied by you. Some optional features, such as automatically starting a quota window, may consume quota. Leave them disabled unless you need them.

OpenRouter, GitHub Copilot and several other services accept credentials in the web interface. Codex and Claude Code require additional setup. The container uses `/data` as its home directory. For a headless installation, stop the app and use onWatch’s [Codex](https://github.com/onllm-dev/onWatch/blob/v2.15.0/docs/CODEX_SETUP.md) or [Claude account](https://github.com/onllm-dev/onWatch/blob/v2.15.0/docs/ANTHROPIC_ACCOUNTS.md) instructions. The private configuration path `/data/.onwatch/.env` corresponds to `data/state/.onwatch/.env` in the app’s data directory. Upstream accepts `CODEX_TOKEN` and `ANTHROPIC_TOKEN` there. Use only credentials you are authorized to use. Restrict the file to the app user (UID 1000, mode 0600) and start the app again. Manually supplied tokens can expire.

## Import usage from scripts

In Umbrel’s app settings, optionally select an **API usage logs** folder from Files. Use a dedicated folder containing only [onWatch JSONL records](https://github.com/onllm-dev/onWatch/blob/v2.15.0/docs/API_INTEGRATIONS_SETUP.md). Do not put keys, prompts or replies there. Each line needs a UTC timestamp, integration, provider, model and token counts. Cost and latency are optional.

The app reads the selected folder at `/data/api-integrations`. Without a selection it uses its own private subdirectory. Imported events stay in SQLite for 60 days by default. Removing a source file does not erase previously imported history. Database cleanup does not delete your source files.

## Storage and updates

The unmodified upstream container runs as UID 1000 behind the Umbrel HTTPS proxy. No container port is published directly. The metrics endpoint requires a separate token. Update through Umbrel. The container filesystem is read-only outside the data and temporary directories.

Use Umbrel backups. For a manual backup, stop onWatch and preserve the entire `data/state` directory, including hidden files, database, profiles, ownership and permissions. Restore it with the app stopped. Protect backups like passwords and back up any selected Files folder separately. Keep your Umbrel recovery material private.
