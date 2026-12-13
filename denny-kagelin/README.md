# Kagelin on Umbrel

A daily planner for tasks, habits, events and focus sessions

## Get started

1. Install Kagelin from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the Umbrel LAN certificate on each device and open Kagelin from the dashboard, typically at `https://umbrel.local:8967`.
2. Leave **Require Umbrel login** enabled. Enter your email address and a unique password of at least 10 characters, then choose **Create owner account**. The first account owns this workspace and registration closes immediately. No verification email is sent.
3. Press **N** to capture your first task. Use **1** for tasks, **2** for habits, **3** for the calendar and **5** for focus sessions. Sign in with the same owner credentials on your other devices.

This package runs the self-hosted edition. You do not need a Kagelin Cloud account, Supabase or SMTP. Browser notifications and offline caching require a trusted secure connection and a compatible browser. Web Push uses the browser vendor’s push service.

## Keep a backup

In **Settings → Account → Backup & Data Portability**, choose **Local Storage → Export** for a portable ZIP. To send backups to a WebDAV server, use the **WebDAV** tab. For a trusted destination on your private network, set `KAGELIN_WEBDAV_ALLOW_PRIVATE_IPS` to `true` in Umbrel’s app settings. Leave this off when you do not need local WebDAV access.

For a full backup, stop Kagelin and copy the entire `data/kagelin` directory to a private location. It contains the SQLite database, server keys and any pre-migration snapshots. Protect the backup as you would your account. Restore the directory while Kagelin is stopped, preserving file permissions and ownership (UID and GID 1000). Run only one instance against this directory.

## Recover the owner password

Set `KAGELIN_RESET_OWNER_PASSWORD` in Umbrel’s app settings to a fresh temporary password of at least 10 characters. Save and restart Kagelin. This signs out existing sessions. Log in with your original email address and the temporary password, clear the setting, then save and restart again. Change your password in Kagelin’s account settings. Use a different temporary value for each recovery.

## Package details

The official [Kagelin 1.57.0](https://github.com/Achyuth072/kagelin/releases/tag/v1.57.0) image is pinned to a multi-architecture digest for AMD64 and ARM64. The app runs as a non-root user on a dedicated Docker network. Umbrel handles HTTPS and access to both the interface and the API. The container publishes no host ports.

### Habit history in 1.57.0

The upstream server opens a second SQLite transaction when it saves several habit entries together. This can interrupt a backup restore or a rest season. The [package fix](config/habit-batches.mjs) makes each entry use the batch’s transaction and keeps individual check-ins unchanged. It runs in memory and checks the exact server bundle before loading. See the [original source](https://github.com/Achyuth072/kagelin/tree/983ad820a37f7030bfe2278d1ff5d7e215a38437) and [license](https://github.com/Achyuth072/kagelin/blob/983ad820a37f7030bfe2278d1ff5d7e215a38437/LICENSE). When updating the image, retest batch imports and remove the fix once upstream handles them directly.

[Self-hosting guide](https://github.com/Achyuth072/kagelin/blob/v1.57.0/docs/self-hosting/README.md) · [Source code](https://github.com/Achyuth072/kagelin) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
