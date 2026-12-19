# ERPNext on Umbrel

Use [ERPNext 16.64.0](https://github.com/frappe/erpnext/releases/tag/v16.64.0) to track quotations, orders, stock, production, projects and payments. This package runs one private site with the official Frappe image, MariaDB 11.8 and Redis 7.4. Docker selects the native AMD64 or ARM64 image. No other Umbrel app is required.

## First launch

1. Install **ERPNext** from Denny’s Community Store. Keep **Require Umbrel login** enabled. This is a multi-service installation. Leave several minutes for downloads, database initialization and site creation. Wait for the first start to finish before rebooting.
2. Open the app from Umbrel. The usual URL is [https://umbrel.local:18519](https://umbrel.local:18519). Use the name on your Umbrel HTTPS certificate if it differs and trust the local certificate on the device you use.
3. Sign in as **Administrator** with the app password shown in Umbrel. The password is applied when ERPNext creates the site. If you change it in ERPNext, keep the new password in your password manager. Umbrel continues to show the original.
4. In the setup wizard, choose the language, country, time zone and currency. Enter the company name and abbreviation. Review the financial year and chart of accounts before recording transactions. Use a separate named user for daily work and assign roles in **Users**.
5. To try the workflow, create an item and a customer, then save a draft quotation. Check the company, taxes, currency and print layout before using real business data.

## Access and services

Umbrel login covers the entire site, including web pages, attachments, Socket.IO and the API. A portal link or an ERPNext API key alone cannot pass this outer login. Keep Umbrel credentials private. This configuration is intended for a trusted browser on your local network. Outgoing mail requires an account configured in ERPNext.

The proxy forwards HTTPS traffic to the bundled Nginx frontend. The web server, realtime service, short and long workers and scheduler use the same site, `erpnext.localhost`. This name identifies the site internally. Use your Umbrel address in the browser. The database, cache and job queue have no published ports. The installer uses a dedicated database account. MariaDB root access stays local to the database container.

## Backup and recovery

For a portable export, search for **Download Backups** in ERPNext. Save a database backup, public files, private files and the site configuration together. Treat the configuration as a secret because it contains database credentials and the key used to decrypt saved passwords.

For a full Umbrel snapshot, stop ERPNext, copy the complete app data and preserve ownership, permissions and symbolic links. Keep the matching Umbrel recovery material separately. Store an encrypted copy off the device and test restores before relying on them.

| Directory | Contents |
| --- | --- |
| `data/mysql` | MariaDB tables and transaction logs |
| `data/sites` | Site configuration, encryption key, public and private files, local backups and image revision marker |
| `data/queue` | Pending Redis jobs |
| `data/logs` | Frappe service logs, which may contain business information |

Restore the directories from the **same snapshot** while the app is stopped. Start with the same package and Umbrel secrets, sign in and verify the company, a transaction and an attachment. Before any update, keep a complete snapshot. The setup service runs migrations when the bundled app revisions change. To roll back a migration, restore the matching pre-update data and package together.

If a first launch fails, check the **setup** and **db** container logs. An exited setup container with status 0 is normal. If the site folder is missing and the database already contains tables, setup stops to protect existing records. Check the snapshot before making any changes. Redact personal data, passwords and keys from support reports.

[ERPNext documentation](https://docs.frappe.io/erpnext/) · [Frappe Docker](https://github.com/frappe/frappe_docker) · [ERPNext source and GPLv3 license](https://github.com/frappe/erpnext/tree/v16.64.0) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
