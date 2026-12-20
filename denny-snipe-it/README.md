# Snipe-IT on Umbrel

Keep track of equipment, software licenses and the people who use them. This community package runs [Snipe-IT 8.8.6](https://github.com/grokability/snipe-it/releases/tag/v8.8.6) and MariaDB 11.8.10 on AMD64 and ARM64. It uses the official [Snipe-IT image](https://hub.docker.com/r/snipe/snipe-it) with the built-in scheduler.

## First visit

1. Install **Snipe-IT** and allow a few minutes for the database migrations. Keep **Require Umbrel login** on, especially until you have claimed the first administrator account.
2. Open the dashboard tile over HTTPS. The usual address is [https://umbrel.local:18524](https://umbrel.local:18524). Use the actual host name on your Umbrel LAN certificate, including any numeric suffix. [Set up HTTPS](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) on each device that will scan QR labels.
3. Review the system check. The database and application key are configured automatically. If **Config File** shows a warning, the container may be unable to check its own LAN address behind Umbrel login. While signed in to Umbrel, open `/.env` on the same app address. Apache should return **403 Forbidden**. Stop and investigate if you can see file contents. Resolve any other failed checks before continuing.
4. Skip the email test until you configure SMTP. Continue through **Create Database Tables** even if there are no pending migrations. Create an administrator with your own site name, username, email address and unique password. Replace any example email address, select the language and currency, and leave the option to email credentials unchecked.
5. Add a category such as **Laptops**, then a model and your first asset. Enter a unique asset tag and select **Ready to Deploy**. Check it out to a person and check it back in when returned. For an existing inventory, see the [import guide](https://snipe-it.readme.io/docs/importing).

## Settings and access

Use the Umbrel app settings to change the time zone from `UTC` to an IANA name such as `Europe/Berlin`. The built-in scheduler checks for due tasks every minute.

Email is optional. The default `array` mailer discards messages, even if a test reports success. To enable reminders and password resets, enter the SMTP host, port, username, password and authorized sender address. Select `smtp` as the mailer and save. Use your provider's recommended settings, usually port 587 with STARTTLS. Confirm that a test message actually arrives. Keep your SMTP password and app settings private.

The Umbrel login also covers the API and uploaded images. A Snipe-IT access token alone cannot sign in to Umbrel. Use the same HTTPS address for bookmarks and printed labels. If the Umbrel hostname changes, restart Snipe-IT, confirm the new address in the browser and check existing labels.

## Storage and recovery

| Directory | Contents |
| --- | --- |
| `data/mysql` | MariaDB inventory, user accounts, settings and history |
| `data/snipeit/data` | Uploaded images, private files and import attachments |
| `data/snipeit/keys` | OAuth keys and any LDAP client certificates |
| `data/snipeit/dumps` | Backups generated inside Snipe-IT |

Keep a full Umbrel backup and the matching recovery information. Before a manual copy, stop the app and back up the entire data directory as one unit. Restore both services from the same point in time. Umbrel derives the application key and database passwords from its seed. A standalone Snipe-IT archive omits the environment and cannot replace that key or a full backup. A new seed can leave encrypted fields unreadable.

MariaDB runs on a private internal network. Neither service publishes a container port. The upstream startup script prepares the volume permissions and runs migrations before starting Apache and the scheduler. The web workers and scheduled commands use the image's unprivileged account.

[Documentation](https://snipe-it.readme.io/docs/overview) · [Source and AGPL-3.0 license](https://github.com/grokability/snipe-it/tree/v8.8.6) · [Product screenshots](https://snipeitapp.com/product) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
