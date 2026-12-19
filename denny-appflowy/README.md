# AppFlowy on Umbrel

Write notes, keep a wiki and track projects in tables and Kanban boards. This package runs [AppFlowy Web](https://github.com/AppFlowy-IO/AppFlowy-Web) and the [official self-hosted server](https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial) on your Umbrel. The [desktop and mobile project](https://github.com/AppFlowy-IO/AppFlowy) has its own release numbers.

## Before installing

Read the [AppFlowy self-hosted commercial license](https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial/blob/main/SELF_HOST_LICENSE_AGREEMENT.md). The images come directly from the publisher. The [free edition](https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial/blob/main/docs/LICENSE_QA.md) allows one member and up to three guests. You do not need a license key, SMTP server, AI provider or external AppFlowy account to use this setup.

The package is designed for personal use through the Umbrel browser gateway. Keep **Require Umbrel login** on. It covers the whole site, including the admin console, uploads, share links and APIs. An invitation alone cannot give a guest access. Native clients cannot establish their own Umbrel session. Do not share your Umbrel password.

## First sign-in

1. Install **AppFlowy** on umbrelOS 2.0 or later. Allow time for ten images to download and for the database to initialize. The compressed download is about 1.1 GB. Leave several gigabytes free for the images, indexes and your files.
2. Trust the Umbrel local HTTPS certificate on your device. Launch the app from the dashboard, typically at [https://umbrel.local:18517/app](https://umbrel.local:18517/app). Use the actual hostname of your Umbrel on every visit.
3. Choose **Create account**. Use your own email address and a unique password. Registration happens locally without a confirmation email. Keep the password in a password manager. The initial server administrator has a separate account.
4. In Umbrel, open **AppFlowy → Settings**, set `GOTRUE_DISABLE_SIGNUP` to `true` and save. This blocks new registrations and restarts the services. On your next visit enter your email and choose **Continue with password**. Magic links and password recovery emails are unavailable.
5. Create a page inside a space. Use the slash menu to add headings, lists or a table. Create a database for a project and add a board view to group tasks by status.

## Administration

Open [the console](https://umbrel.local:18517/console) on the same host and port. Use `admin@example.com` and the initial password under **Default credentials** in Umbrel. Reserve this account for administration. Store any new password separately. Umbrel continues to show the original one.

The proxy terminates HTTPS on Umbrel. An internal gateway routes the web UI, authentication, API, WebSockets, signed uploads and console. Service ports stay inside the app. The backend has no external Docker network. AppFlowy’s outbound connections are disabled, and the package leaves mail, AI models, MCP, online activation and the MinIO console disabled. The browser may still contact third parties when you open links or embed external media.

## Backups and recovery

Stop AppFlowy before a manual backup. Copy the full app data directory as one unit and retain its permissions, Umbrel recovery material and settings. The following directories move together when you move app storage.

| Directory | Contents |
| --- | --- |
| `data/postgres` | Accounts, workspaces, database records and page state |
| `data/minio` | Attachments, imports and document data stored as objects |
| `data/redis` | Queued work and live state, including the append-only log |
| `data/search` | Local keyword indexes |

Restore all four directories from the same backup on a stopped installation with the same Umbrel secrets. Open a known note and download an attachment before resuming work. The separate upstream Backup service and its restore tooling are outside this package.

## Version and maintenance

The package follows the server release. This revision pairs Cloud, GoTrue, Worker and Search 0.23.2 with Web 0.22.12 and Admin 0.23.0, using the [publisher’s deployment matrix](https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial/tree/add7134c1d36847755dbf8136ef2d8cc55ce90d2). It includes PostgreSQL 16 with pgvector, Redis 7.4 and MinIO. Images are pinned by multi-platform digest for AMD64 and ARM64. Back up before changing versions.

[AppFlowy documentation](https://appflowy.com/docs) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
