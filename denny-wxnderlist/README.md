# Wxnderlist for Umbrel

This independent community package runs the [Wxnderlist beta](https://github.com/myobie/wxnderlist) with its web interface, PostgreSQL 17 and local file storage. The package version identifies the build date. See the [build repository](https://github.com/dennysubke/wxnderlist-umbrel) for the source revision, image and integration changes.

## First sign-in

1. Install the app and open it from your Umbrel over HTTPS. Trust your own Umbrel certificate on the device. Leave **Require Umbrel login** enabled.
2. Enter your name, email and the **app password** from the app's credentials in Umbrel. This creates the administrator. Use the same email and app password to sign back in. Keep this password private.
3. Create a list and add a task. Under **Settings → People**, add each collaborator separately. Send their one-time sign-in link privately. Invite the new person to the lists you want to share.

## Other devices

A compatible client needs network access to this Umbrel and must trust its HTTPS certificate. Choose a self-hosted server and use the app's full HTTPS address, including the port (8501 by default). For your own account, open **Settings → Account → Add a Device** in the web app. Use the link or your email and the displayed code. Sign out a lost device in account settings.

Umbrel protects the web interface, including the administrator form. The client sign-in endpoints, sync socket, API, backup endpoint and signed file links can reach Wxnderlist directly for its own access checks. Keep the service on a trusted network. A person using the web interface also needs access through Umbrel.

## Settings and backups

- Email delivery is optional. To send mail, configure the SMTP host, port, TLS mode, username, app password and sender in the Umbrel app settings.
- Enable list chat in the same settings if needed. Task comments work without it.
- Stop the app before copying its entire `data/server` directory. Keep the database, signing key and files together. Protect backup copies and restore them with the app stopped. Preserve file ownership and permissions. Start the app and verify a list and an attachment.
