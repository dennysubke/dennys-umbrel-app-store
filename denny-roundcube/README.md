# Roundcube on Umbrel

A webmail client for your existing mailbox

Roundcube gives an existing mailbox a web interface on your Umbrel. Your mail provider handles message storage, delivery and mailbox passwords. You can also use an account on your own mail server, including mailcow or Stalwart.

## Connect your mailbox

1. Install **Roundcube** from Denny’s Community Store. In the Umbrel dashboard, open Roundcube’s **Settings → Advanced settings**.
2. Enter the incoming and outgoing server names from your provider in the two environment fields below. The hostnames must be reachable from your Umbrel and match the mail servers’ TLS certificates.
3. Save the settings and open Roundcube from the dashboard. Sign in with the username your provider uses for IMAP (often the full email address) and the mailbox password or provider-issued app password. Roundcube uses the same credentials for SMTP.

| Setting | Common value | Alternative |
| --- | --- | --- |
| `IMAP_SERVER` | `imap.example.org` or `ssl://imap.example.org:993` | `tls://imap.example.org:143` for STARTTLS |
| `SMTP_SERVER` | `smtp.example.org` or `tls://smtp.example.org:587` | `ssl://smtp.example.org:465` for implicit TLS |

Replace the example hosts with your provider’s values. Enable IMAP access with your provider if needed. This package supports password and app-password sign-in. Providers that require an OAuth-only sign-in need a separate OAuth client configuration. To change provider, update both server fields and sign in again.

## Data and backups

The dashboard opens Roundcube over HTTPS on port **8741**. The address book, identities, preferences and sessions live in `data/db/sqlite.db`. Use Umbrel’s backup feature or stop the app before copying its data directory. Back up the mailbox itself with your mail provider.

For a mail server using a private certificate authority, place its public PEM CA certificate in `data/trust/mail-ca.pem` inside Roundcube’s app data and restart the app. Keep the CA private key on the issuing server.

[Roundcube](https://github.com/roundcube/roundcubemail) · [Official Docker image](https://github.com/roundcube/roundcubemail-docker) · [Gallery screenshot sources](https://roundcube.net/screens/)
