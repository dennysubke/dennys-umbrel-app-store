# Canvix on Umbrel

Create posters, social graphics and presentations in the browser. The package uses the official [Canvix 0.36.2](https://github.com/mir-ashiq/canvix/releases/tag/v0.36.2) and PostgreSQL 17.12 images on Linux AMD64 and ARM64. Both images are pinned to multi-platform digests.

## First design

1. Trust your Umbrel’s local HTTPS certificate on the device you use for editing. Open Canvix from the Umbrel dashboard, usually at [https://umbrel.local:18484](https://umbrel.local:18484). Give the first start a moment to set up the database and load the templates.
2. Select **Start designing**. Open the **CV** account menu at the top right and choose **Create a free account**. Pick a username and password. Canvix does not require email.
3. Choose a template or a blank size. Add text and images, then wait for **All changes saved** before closing the editor. Use **Download** to export a local copy. Open **Projects** to resume editing.

Keep the Umbrel login enabled. It covers the editor, API and shared links. Anyone who can reach the app through that login and has a guest design’s link can edit it. For a design created while signed in, other link holders can view the design and only the owner can edit it. Treat links as private. Never share your Umbrel password to invite a collaborator.

## Administration and optional services

Create your own account **before** granting administrator access. In Umbrel’s app settings, set `CANVIX_ADMIN_USERS` to your exact Canvix username. Save, let the app restart, sign in again and open **Admin** or `/admin`. No username has administrator rights on a fresh install. Only list accounts you control or trust. Each listed name receives access as long as it remains in that setting. The [admin console](https://github.com/mir-ashiq/canvix/blob/v0.36.2/docs/ADMIN.md) can close sign-ups and disable anonymous editing.

Umbrel also exposes the individual upload limit (`CANVIX_MAX_MEDIA_MB`, initially 32 MB) and the library quota per account or guest browser (`CANVIX_UPLOAD_QUOTA_MB`, initially 256 MB). Monitor disk space as your library and project history grow.

Basic editing and export need no external keys. Fonts and the on-device background removal model can download from external servers. On-device removal processes the photo in your browser. You can connect AI and stock media providers in Canvix. Check what data you send before using them on private projects.

## Storage and recovery

Umbrel serves HTTPS on port 18484. Neither container publishes a host port. Only Canvix can reach PostgreSQL on its internal Docker network. Umbrel supplies an app-specific database secret. Migrations and template updates run on startup.

PostgreSQL holds projects, accounts, version history, media and provider settings. Use Umbrel’s backup feature or stop Canvix before copying the complete `data/postgres` directory. Protect the backup and your Umbrel recovery information. Restore with the same database credentials and PostgreSQL major version. An exported image or PDF does not contain your project history.

[Upstream self-hosting guide](https://github.com/mir-ashiq/canvix/blob/v0.36.2/docs/DOCKER.md) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
