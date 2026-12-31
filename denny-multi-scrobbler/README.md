# Multi-Scrobbler on Umbrel

A listening history hub for multiple music services

## First connection

Use the device’s HTTPS .local address. Sign in as `admin` with the initial password in Umbrel. A changed password takes precedence. The dashboard starts empty. No accounts or external services are bundled.

Use the app terminal’s Node.js runtime or an offline backup to prepare `/config/config.json` (`data/config` on disk). Follow the [upstream configuration guide](https://github.com/FoxxMD/multi-scrobbler/tree/0.21.7/docsite/src/content/docs/configuration) for a polling source and a client. Use distinct IDs and dedicated credentials. Restart the app and confirm that both cards are running. Play one track and check the destination before importing history. Review duplicate settings first. Umbrel login also covers the API: unattended inbound webhooks may not work. Do not expose a second port or disable authentication.

## Recovery

Stop the app and encrypt a backup of `data/config`, including settings, account data, application keys, logs and history. Restore with ownership 1000:1000 on the same version. Review remote destinations before resuming. Restoring local data cannot undo submissions to external services.
