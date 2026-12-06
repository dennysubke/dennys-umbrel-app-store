# OpenTodo on Umbrel

Plan your day in Today, organize a project on a Kanban board and invite other people to work on it with you.

## First sign-in

1. Open **OpenTodo → App settings → Default credentials** on your Umbrel and copy the generated password.
2. Launch OpenTodo from the dashboard. Paste the copied value into **Setup token**, then enter your name, email and a password of your choice to create the owner account.
3. Use your email and chosen password to sign in on other devices. To add someone else, open **Settings → People → Users and invitations** and copy an invitation link. Public sign-up is off by default.

## Connecting your devices

Open the app using the HTTPS address from your dashboard (port **9481**). Trust Umbrel’s local certificate authority on each device to use offline mode, push notifications and passkeys. The same address connects the OpenTodo mobile apps. For a personal domain, set **OPENTODO_BASE_URL** in Umbrel’s app settings to the full HTTPS origin, including a nonstandard port if you use one.

To connect a calendar or reminders app, enable **Settings → Integrations → Calendar apps** and use the CalDAV address and app password shown there.

## Backups

Umbrel stores the SQLite database, attachments and local OpenTodo backups together in the app’s `data` folder. Include the whole folder in a filesystem backup and stop OpenTodo before making a manual copy. You can also create a backup from **Settings → Server → Backups** while the app is running.

[OpenTodo documentation](https://open-todo.app/docs/) · [OpenTodo 1.16.0 release](https://github.com/OpenTodoApp/OpenTodo/releases/tag/v1.16.0)

The store icon and app screenshots are from the [OpenTodo 1.16.0 brand kit](https://github.com/OpenTodoApp/OpenTodo/tree/v1.16.0/brand) and [screenshot collection](https://github.com/OpenTodoApp/OpenTodo/tree/v1.16.0/docs/screenshots/site).
