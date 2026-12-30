# 4ga Boards on Umbrel

A Kanban board for organizing tasks and tracking deadlines together

## Get started

1. Open **4ga Boards** from your Umbrel dashboard over HTTPS. If your device asks for a certificate, follow the [Umbrel HTTPS guide](https://umbrel.com/support/basics/accessing-your-umbrel-over-https).
2. Sign in as **admin** with the initial password in Umbrel’s app credentials. Change that password under **Profile and Settings**. Set your own name and replace the placeholder address `admin@umbrel.local`. Umbrel continues to show the original password after you change it in the app.
3. Choose **Add Project**, then **Add Board**. Start with a blank board or import a Trello JSON export. Add a list and a card, then open the card to add a checklist, a deadline or an attachment.
4. To work with others, create their accounts under **Settings → Users** and add them to a board. Registration is closed by default. Give each member a separate account. Keep the Umbrel owner password private.

## Access and privacy

The package enables Umbrel login in front of the built-in 4ga Boards login. Other accounts also need access through that gate. For a shared local board, first change the admin password and verify that registration is closed. If you choose to turn off **Require Umbrel login** in the app settings, anyone who can reach the app can reach the 4ga Boards sign-in screen. Restrict access to your trusted network.

Use Umbrel’s local HTTPS name on port **8494**. For a reverse proxy, forward WebSocket upgrades and set `BASE_URL` to the exact public HTTPS origin without a trailing slash. If using a second trusted address, add it to `CLIENT_URLS` with its port. These values control which browser origins can sign in and open live connections. Use only addresses you control. The local name is the default.

The web service and PostgreSQL use internal Docker networks. Only the Umbrel proxy connects to the frontend. Neither service publishes a host port. Local accounts, in-app updates and file uploads work without an external account. Outbound email, external sign-in and the publisher’s system announcements are unavailable in this configuration.

The upstream [system notification initializer](https://github.com/RARgames/4gaBoards/blob/v3.3.17/server/config/system-notifications.js) looks up the public IP and registers the instance even when notifications are disabled. The read-only [local override](system-notifications.js) skips this startup task. Review it when changing the pinned release. Check the [release notes](https://github.com/RARgames/4gaBoards/releases) for security and update notices.

## Storage and backups

| Directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 18 cluster with accounts, projects, boards, comments and tasks |
| `data/attachments` | Uploaded files and previews |
| `data/avatars` | Profile pictures |
| `data/backgrounds` | Uploaded project and board artwork |

Use Umbrel backups. For a manual copy, stop the app first and copy the entire `data` directory together. Preserve ownership and permissions. Restore the database and files from the same backup on a compatible PostgreSQL version. Keep your Umbrel recovery information safe. The database password, session key and initial admin password are derived separately from your Umbrel. Board exports are useful for moving individual boards but do not replace a full backup.

## Package

The upstream images are pinned to multi-platform indexes for AMD64 and ARM64. This is a single web instance using the [upstream configuration without Redis](https://github.com/RARgames/4gaBoards/blob/v3.3.17/docker-compose-no-redis.yml). Upload rate limits are held in memory and reset on restart. The server applies database migrations on startup and seeds the admin only when creating the database.

[Documentation](https://docs.4gaboards.com/) · [Source](https://github.com/RARgames/4gaBoards) · [Gallery and artwork](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-4gaboards) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
