# Bitwarden on Umbrel

The [Bitwarden server](https://github.com/bitwarden/server) and web vault run together in Bitwarden’s [official Lite image](https://github.com/bitwarden/self-host/tree/7b1587fa2db6c3324a26b0ba24574aa2d938ac61/bitwarden-lite). This independent community package uses SQLite and supports AMD64 and ARM64. It does not import an existing cloud vault or change a Vaultwarden installation.

## Set up the vault

1. Use umbrelOS 2.0 or later. Under **Settings → Advanced settings**, install and trust the local Umbrel certificate on every device you plan to use. Check the hostname on the certificate. Keep **Require Umbrel login** enabled.
2. Request a unique installation ID and key at [bitwarden.com/host](https://bitwarden.com/host/). Select the region matching your Bitwarden account or subscription. Keep both values private and save a separate copy. Each installation needs its own pair.
3. Open Bitwarden from the Umbrel dashboard. Use the HTTPS hostname, normally **https://umbrel.local:18943**. Choose EU or US, enter the ID and key and optionally add outgoing email settings. Only the format of these inputs is checked locally. Bitwarden validates the credentials when a cloud feature needs them.
4. Choose **Start Bitwarden**. On the first run, Lite initializes the database and generates the signing certificate. Allow a few minutes. The setup page opens the web vault when the database is ready.
5. Choose **Create account**. Use a unique master password and keep it safe. Set up two-step login under **Settings → Security** in Bitwarden and store your recovery code separately.
6. Once your accounts exist, open the Bitwarden app settings in Umbrel and set `globalSettings__disableUserRegistration` to `true`. Save to restart the server. Existing accounts keep working.

If you already use Bitwarden elsewhere, this is a new server. Follow [Bitwarden’s import guide](https://bitwarden.com/help/import-data/) to move data. Check your items and attachments before removing any other copy.

## Connect a client

In a [Bitwarden client](https://bitwarden.com/help/change-client-environment/) that trusts your Umbrel certificate, select **Self-hosted**, enter the complete HTTPS address with port 18943 and use the new vault credentials. Connect from the same trusted network. Some clients or operating systems restrict locally issued certificates. Resolve trust errors before entering your master password. Do not forward the port on your router.

The web vault, setup form, account registration and system administrator portal require an Umbrel session. Web links such as Send also open through that login. API, identity, notification, icon, attachment and discovery routes can be reached without the Umbrel cookie so native clients can use Bitwarden’s own authentication. The package does not enroll a system administrator. The admin service runs the database migrations.

## Email and regional services

The personal vault works without a mail server. For email verification, invitations, password hints and email-based login codes, configure [outgoing SMTP](https://bitwarden.com/help/smtp-configurations/). Use your provider’s sender address and credentials. Select STARTTLS or implicit TLS and set the matching port, commonly 587 or 465. Leave both credentials blank only for a trusted relay. SMTP passwords containing a dollar sign are unsupported. Keep a working second login method before relying on email.

To replace the installation credentials or change email settings, set `REOPEN_SETUP` to `true` in Umbrel and save. This temporarily takes the vault offline. Reopen Bitwarden, enter the complete settings again and start it. The form never displays old secrets. Return `REOPEN_SETUP` to `false` and save so future restarts go directly to the vault. Changing regions does not migrate a subscription.

Bitwarden can contact external services for site icons, push notifications, license checks and other enabled features. EU and US deployments use the corresponding [regional endpoints](https://bitwarden.com/help/server-geographies/). A paid feature still requires the appropriate [Bitwarden license](https://bitwarden.com/help/licensing-on-premise/).

## Storage and recovery

| App data directory | Contents |
| --- | --- |
| `data/bitwarden` | SQLite vault, attachments, identity certificate, key ring, licenses, application logs and private installation settings |
| `data/backups` | Lite archives scheduled for midnight UTC with seven-day retention |

Treat both directories as sensitive. The local setup file `umbrel-installation.json` has mode 0600 and holds the installation key and any SMTP password in plain text. The daily archives include that file and the data-protection keys. **A database file by itself cannot restore the vault.** Protect the entire backup, keep an encrypted copy off the device and verify it before any update or uninstall. Local archives share the app’s storage and can be lost with it.

For a full recovery, restore the complete app from an Umbrel backup. For a Lite archive, stop the app, preserve the current data separately and follow [Bitwarden’s backup and restore procedure](https://github.com/bitwarden/self-host/blob/7b1587fa2db6c3324a26b0ba24574aa2d938ac61/bitwarden-lite/backup/README.md). Restore the configuration and SQLite database together to a clean data directory using the matching image. Start the server and verify that an existing account can open an item and an attachment.

## Package details

Umbrel terminates HTTPS. Lite listens on internal port 8080 on an app-specific bridge with no published container ports. It runs as UID and GID 1000 with a read-only root filesystem, no Linux capabilities and no privilege escalation. The setup program uses Python included in the upstream image. It accepts form submissions only on the configured HTTPS origin and hands control to the original entrypoint once the settings are saved. It never handles the Bitwarden master password.

[Lite deployment guide](https://bitwarden.com/help/install-and-deploy-lite/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
