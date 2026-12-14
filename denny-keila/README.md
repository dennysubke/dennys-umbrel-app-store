# Keila on Umbrel

A newsletter editor for email campaigns and subscriber lists

## First sign-in

1. Allow time for the native build. A fresh install downloads and compiles Keila, including its web editor. Keep the device online during installation. No other Umbrel app is required.
2. Open **Keila** from the dashboard, typically at `https://umbrel.local:5102`. Trust the local Umbrel certificate and use the hostname shown on your device.
3. Sign in as `admin@keila.invalid` with the password under **Default credentials** in Umbrel. Open **Account → Change Password** and save the new password in a password manager. Umbrel continues to show the original password. The administrator address has no mailbox and cannot receive password resets.
4. Choose **Create your first project**. You can import contacts, design a form or draft a campaign before connecting an email provider.

## Send a newsletter

Open your project and select **Manage Senders → Create your first sender**. Configure your sending service, for example SMTP, Amazon SES, Mailgun, SendGrid or Postmark. Verify the sender address with your provider. Choose this sender when composing a campaign or enabling double opt-in. Test delivery and the unsubscribe link with your own mailbox first.

Keila runs its own sign-in page. Account registration is disabled. Reader links and public forms can be opened by anyone who can reach the app and has the link. Treat uploaded images and public campaign archives as public content.

## Make links work outside your network

The default address works on your LAN. For outside readers, arrange an HTTPS reverse proxy with a publicly trusted certificate, WebSocket forwarding and a dedicated hostname for Keila. Forward requests only to the Keila app, keeping the Umbrel dashboard and database private. Set `KEILA_PUBLIC_HOST` in the app settings to the hostname alone, for example `news.example.org`. Keila will generate links on HTTPS port 443. Use that same external origin for editing so live previews can connect.

Save the settings before sharing forms or sending campaigns. Existing messages keep their original URLs. Test signup, confirmation, image loading and unsubscribe links from outside the LAN. Clear the hostname to return to the local address. Installing this package does not publish a domain or open router ports.

## System email

Account messages have a separate mail configuration in Umbrel. Leave the host empty to keep delivery off. For accounts with a mailbox, set the following values together and save the settings.

| Setting | Purpose |
| --- | --- |
| `MAILER_SMTP_HOST` | Provider hostname |
| `MAILER_SMTP_FROM_EMAIL` | Verified sender address |
| `MAILER_SMTP_USER` | Login name, defaults to the sender address |
| `MAILER_SMTP_PASSWORD` | Dedicated app password |
| `MAILER_SMTP_PORT` | Usually 587 or 465 |
| `MAILER_SMTP_TLS_MODE` | Auto selects implicit TLS on 465 and STARTTLS on other ports |

## Data and maintenance

Stop Keila before a manual backup. Keep `data/postgres` and `data/uploads` together with the Umbrel recovery material used for app secrets. Protect backups as they contain subscriber data and sender credentials. Restore them together. Keila migrates the database on startup and seeds the administrator only once. Restarting preserves the password you set.

The app builds [Keila 0.40.2](https://github.com/pentacent/keila/tree/d5f83d32bb0141265490755e893111d9fd3e9e1b) for AMD64 and ARM64. The [build instructions](hooks/build/Dockerfile) pin the release archive and take the Phoenix LiveView 1.1.35 dependency from [upstream](https://github.com/pentacent/keila/commit/2d630d1629ff500824edbfd2f1aa18d29d902845). The package also marks the session cookie as secure and adds a package source link to the footer. PostgreSQL 17 runs on an internal network. The web service runs without root privileges. Leave internet access available for delivery through your configured provider.

[Keila documentation](https://www.keila.io/docs/) · [Senders](https://www.keila.io/docs/senders/) · [Configuration](https://www.keila.io/docs/configuration/) · [AGPLv3 license](https://github.com/pentacent/keila/blob/v0.40.2/LICENSE.md)
