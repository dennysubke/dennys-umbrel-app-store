# AliasVault on Umbrel

This community package runs the [upstream AliasVault image](https://github.com/aliasvault/aliasvault) on 64-bit AMD and ARM systems. It requires umbrelOS 2.0 or later, 1 GB of available memory and at least 5 GB of free storage. The package is maintained independently of AliasVault and Umbrel.

## Create your vault

1. On a computer, follow the local HTTPS instructions under **Umbrel → Settings → Advanced settings**. Trust your own Umbrel’s certificate and open the app from the dashboard.
2. While signed in to Umbrel, open the same address with `/admin/` appended. For example, use `https://umbrel.local:18481/admin/` if your device is named `umbrel`.
3. Sign in as `admin` with the app password shown by Umbrel. Open **Users → Invites** and choose **Create invite** with the default limit of one account.
4. Copy the invitation link into a new tab. Choose a personal username and a separate, strong master password. Store your recovery information offline. After setup, the regular app icon opens the vault.
5. Keep public registration off. To add another account, issue a separate invitation. Protect the admin account with two-factor authentication.

The Umbrel password initializes the administrative account only. Changing that password in AliasVault takes precedence over the initial password. An administrator cannot recover a forgotten vault master password.

## Connect a client

In the browser extension, select **Self-hosted** and use the full HTTPS address including the port, for example `https://umbrel.local:18481`. The client adds `/api` automatically. If a separate custom API URL is requested, use `https://umbrel.local:18481/api`.

The app gateway requires an Umbrel session for `/admin/`. The vault and API use AliasVault authentication so companion clients can sign in. Use a trusted network. For mobile clients, use an HTTPS hostname with a publicly trusted certificate as described in the [installation guide](https://docs.aliasvault.com/installation/docker-compose/). Keep the administration area private.

## Optional incoming email

**Public SpamOK aliases have public inboxes.** Anyone who knows the address can read messages. Use them only for disposable, non-sensitive mail. Use a private domain for account recovery or other sensitive messages. See [private and public domains](https://docs.aliasvault.com/installation/docs/private-vs-public-email/).

The package reserves two high TCP ports for inbound SMTP. The mail listener stays off until you set **PRIVATE_EMAIL_DOMAINS** in the app settings. No router changes are needed for the password vault.

1. Choose a dedicated domain or subdomain, such as `alias.example.org`. Keep your primary mailbox’s existing MX records intact.
2. Point a DNS A record for `mail.example.org` to your public IPv4 address. Set an MX record on `alias.example.org` with priority 10 and target `mail.example.org`.
3. Set **PRIVATE_EMAIL_DOMAINS** to `alias.example.org` and **SMTP_ADVERTISED_HOSTNAME** to `mail.example.org`. Save and allow the app to restart.
4. If your ISP permits inbound mail, forward external TCP 25 to TCP 25251 on Umbrel and external TCP 587 to TCP 25587. These are receive-only SMTP endpoints. Never forward the database port.
5. For STARTTLS, provide a combined PEM certificate chain and private key for the mail host under `data/certificates/smtp/`. Restrict access to that file and enable **SMTP_TLS_ENABLED**. Check the admin logs after restarting. If the certificate is invalid or missing, upstream falls back to plaintext SMTP.

## Storage and recovery

Back up the complete app data folder securely. It contains PostgreSQL and application data in `data/database`, persistent keys and password hashes in `data/secrets`, certificates in `data/certificates` and logs in `data/logs`. For manual file copies, stop the app first and restore these directories together with their ownership and permissions. Keep a separate encrypted vault export and your master password somewhere safe.

For packaging issues use [the community store tracker](https://github.com/dennysubke/dennys-umbrel-app-store/issues). For application issues use [AliasVault support](https://github.com/aliasvault/aliasvault/issues). Never post passwords, invitation links or vault contents.
