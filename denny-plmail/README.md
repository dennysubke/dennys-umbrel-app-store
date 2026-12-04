# plMail on Umbrel

A unified inbox and calendar for your existing mailboxes

Open plMail from the Umbrel dashboard and sign in as **admin@plmail.local** with the password in the app’s Umbrel details. The first launch creates the administrator before it starts serving requests. You can edit the account under **Admin → Users** and change your password under **Settings → Security**. Later starts keep your accounts and passwords.

## Connect your mailbox

Under **Settings → Mail accounts**, add the address you already use. Enter your provider’s IMAP and SMTP hosts, ports, encryption settings and credentials. Some providers issue app passwords for this purpose. plMail syncs a local copy of the mailbox and sends through your provider. Only the HTTPS interface uses a host port (`30519`).

Use the HTTPS address opened by Umbrel and trust the Umbrel certificate authority on devices using the local name. To use your own domain, enter its full HTTPS origin in **APP_PUBLIC_URL** in Umbrel’s advanced app settings. Forward requests to the app, including the streaming endpoint `/.well-known/mercure`. For Google or Microsoft OAuth, register the redirect URI shown by plMail in your provider’s console. Provider push callbacks require a publicly reachable HTTPS address. On the LAN you can use IMAP without registering an OAuth application.

[Connecting an IMAP mailbox](https://github.com/karatektus/pl_mail/blob/v0.5.0/docs/providers/imap-smtp.md) · [Google](https://github.com/karatektus/pl_mail/blob/v0.5.0/docs/providers/google.md) · [Microsoft](https://github.com/karatektus/pl_mail/blob/v0.5.0/docs/providers/microsoft.md) · [Reverse proxy](https://github.com/karatektus/pl_mail/blob/v0.5.0/docs/install/reverse-proxy.md)

## Back up and restore

Stop plMail before making a filesystem copy of the entire `data` directory. It contains PostgreSQL in `data/postgres`, attachments, raw messages, uploads and credentials’ encryption keys under `data/plmail`, and the web and push service state in `data/caddy-data` and `data/caddy-config`. Keep these together. Losing `data/plmail/secrets` makes saved mailbox credentials unreadable. Umbrel derives the PostgreSQL password from this installation’s app seed. For a move to an Umbrel with a different seed, restore a logical database dump into the new database and restore the original mail files and secrets while plMail is stopped.

[Upstream backup and restore guide](https://github.com/karatektus/pl_mail/blob/v0.5.0/docs/install/backup-restore.md)
