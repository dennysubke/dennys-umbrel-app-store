# Many Notes on Umbrel

A Markdown notebook with backlinks, tags and shared vaults

## First sign-in

1. Install **Many Notes** from Denny’s Umbrel App Store. Trust the Umbrel HTTPS certificate on your device and keep **Require Umbrel login** on.
2. Open the app from Umbrel or visit [Many Notes on your Umbrel](https://umbrel.local:6683/). Use your own local hostname if it differs.
3. Choose **Sign up**, enter your name, email and a unique password, then choose **Register**. The first account becomes the super admin. Registration closes automatically. There is no default password.
4. Review the admin settings. Open the user menu in the upper right and select **Vaults**. Explore **Starter Vault**, use **+** to create a vault or select **Import vault** to open a ZIP of Markdown notes and attachments.

## Write and share

In a note, type a tag such as `#coast`. Select it in the sidebar to see related notes. A link such as `[Tides](/Route/Tides.md)` adds a backlink to the destination note. Use the magnifying glass to search the current vault.

To work together, give each collaborator access to the app through Umbrel. Enable **Registration** under **Admin → Settings** while they create their own Many Notes accounts, then turn it off again. Open the intended vault and choose **Collaboration → Invite user** from its menu. Each person needs their own account. Keep your Umbrel password private.

## Backups and recovery

Use **Export** in a vault’s menu to take a portable ZIP of its files. Use Umbrel backups to preserve accounts, permissions, settings and all vaults together. For a manual backup, stop the app and copy the entire `data` folder, including hidden files. Restore all folders from the same backup before starting the app.

| Folder | Contents |
| --- | --- |
| `data/private` | Markdown files and attachments under `vaults/`, plus the generated application and service keys in `.keys.env` |
| `data/database` | SQLite database with accounts, permissions, note content and metadata |
| `data/typesense` | Full-text search index |
| `data/logs` | Application logs |

Treat these files as private. Edit notes in Many Notes so the database, files and search index stay in sync. The app does not require an external database or an email service. Store your credentials in a password manager. An admin can generate a password reset link for another user under **Admin → Users**.

If you lose the super admin password, run the following command in the Umbrel host terminal. Open the one-time link in a browser signed in to Umbrel and signed out of Many Notes. Keep the link private.

```sh
sudo docker exec -u www-data denny-many-notes_web_1 php artisan users:create-super-admin-password-link
```

## How it runs

The official multi-architecture image includes SQLite, Typesense and the Reverb service for live updates. At startup the image sets file ownership and switches to UID and GID 1000. Only the Umbrel gateway exposes a port. The app uses your Umbrel hostname for generated links. Under **Admin → Settings**, you can disable the daily check for new releases on GitHub. Install upgrades through Umbrel.

[Project](https://github.com/brufdev/many-notes) · [Release notes](https://github.com/brufdev/many-notes/releases/tag/v0.19.1) · [Troubleshooting](https://github.com/brufdev/many-notes/blob/v0.19.1/docs/support/faqs.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
