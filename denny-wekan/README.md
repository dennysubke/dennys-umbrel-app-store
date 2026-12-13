# WeKan on Umbrel

A Kanban board for planning projects and tracking tasks together

## Get started

1. Install WeKan from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the local Umbrel certificate and open WeKan from the dashboard, typically at `https://umbrel.local:8963`.
2. Leave **Require Umbrel login** enabled. Register a username, email address and password in WeKan. The **first account becomes the administrator**. Save the password in a password manager. Registration works without an outgoing mail server.
3. Choose **Add Board**. Start with a private board and add lists such as **To do**, **In progress** and **Done**. Add a card, give it a due date and try the calendar from the board view menu.

## Share a board

Everyone needs access through Umbrel as well as a WeKan account. To prevent additional sign-ups, open **Admin Panel → People → Login** and clear **Self-Registration**. Set up outgoing mail before relying on invitation links or password resets. See [Adding users](https://github.com/wekan/wekan/blob/v13.54/docs/Features/Login-Page/Adding-users.md). Avoid sharing your Umbrel password with collaborators.

The package derives the HTTPS address from Umbrel’s local hostname and app port. For a reverse proxy, forward WebSocket traffic and set **ROOT_URL** in the Umbrel app settings to the full HTTPS origin, including a nonstandard port if needed. The Umbrel login also covers the REST API. A WeKan token alone cannot pass that login.

## Storage and backup

The pinned [WeKan 13.54 image](https://github.com/wekan/wekan/releases/tag/v13.54) runs on AMD64 and ARM64. WeKan starts its own FerretDB process backed by SQLite on loopback. Only Umbrel’s app proxy serves the web interface. No separate database service or host port is needed.

For a consistent manual backup, stop WeKan in Umbrel and copy the entire `data/wekan` folder. This includes the database under `files/db`, file attachments under `files/attachments` and avatars under `files/avatars`. Keep backups private. Restore the complete folder with its ownership intact while WeKan is stopped, then start the app and check a board and an attachment.

[WeKan documentation](https://wekan.fi/docs/) · [Source code](https://github.com/wekan/wekan) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
