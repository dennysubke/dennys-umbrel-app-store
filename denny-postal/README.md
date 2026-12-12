# Postal on Umbrel

A mail delivery platform for your apps and websites

Use Postal to send notifications over SMTP or the HTTP API, investigate delivery attempts and route incoming mail to other services. For personal inboxes, use a separate IMAP or webmail service.

## First sign-in

Use umbrelOS 2.0 or later with at least two CPU cores, 4 GB of RAM and 25 GB of available disk space. Leave additional space for mail, backups and the build cache. The first ARM64 build can take several minutes. Postal recommends a dedicated server for production mail.

1. Open **Postal** from Umbrel and trust Umbrel’s local HTTPS certificate. Sign in as `admin@postal.local` with the app password under **Default credentials**. Postal manages access to the page and the API.
2. Open **My Settings** and change the name and password. Configure outbound notifications before relying on email verification or password resets. Umbrel continues to display the original credentials.
3. Choose **Create the first organization**, then **Build a new mail server**. Select **Development** to hold messages for inspection. Live mode delivers them to real destinations.
4. Add a domain you control under **Domains**. Follow its DNS setup page. Create a separate **SMTP** or **API** credential for each app under **Credentials**. Use **Help** to find the SMTP username. The SMTP password is the credential key. Never give client apps the administrator password.
5. Submit a test message and open **Messages → Held**. Check the sender, recipient and content before enabling live delivery.

## Ports

| Service | Address | Purpose |
| --- | --- | --- |
| HTTPS | `https://umbrel.local:8957` | Dashboard and `/api/v1/`. Use the actual hostname shown by Umbrel. Keep this port private. |
| SMTP with STARTTLS | TCP 12525 | Receives submissions and inbound mail. Require STARTTLS in client settings and verify the certificate. |
| Internet mail | TCP 25 | Direct delivery connects to remote mail servers on port 25. For inbound mail and bounces, forward public TCP 25 to Umbrel TCP 12525. |
| MariaDB | Internal only | Stores users, keys, message bodies, delivery history and queues. |

The app creates a self-signed certificate for local SMTP. Trust the public file `data/config/local.cert` only after verifying it on your device. It is separate from the Umbrel HTTPS certificate. Avoid IP-based SMTP credentials on shared networks.

## Before live delivery

Check that your provider permits outbound TCP 25 and offers a suitable public IP with reverse DNS. A port forward cannot lift an outbound block. Use a dedicated hostname and DNS-only records for SMTP. The package does not change your router or DNS.

1. Set **POSTAL_SMTP_HOSTNAME** in the Umbrel app settings, for example `postal.example.org`. This sets the SMTP greeting, HELO and the DNS names below. The management address remains on Umbrel.
2. Point the hostname to your public IP using A and, only with working IPv6 delivery, AAAA. Ask the IP provider for a matching PTR record.
3. Install a matching PEM chain in `data/config/smtp.cert` and an unencrypted PEM key in `data/config/smtp.key`. Keep both readable by UID 1000 and the private key at mode 0600. Restart after installation and renewal. The app checks the custom pair at startup. Remove both files to return to the local certificate.
4. Configure the following records for your own host. Follow the [DNS guide](https://docs.postalserver.io/getting-started/dns-configuration/) and check the [sending domain](https://docs.postalserver.io/features/sending-domains/) page in Postal. Merge SPF rules into an existing SPF record. Keep the existing MX records for mailboxes hosted elsewhere.

| Example name | Records |
| --- | --- |
| `spf.postal.example.org` | SPF TXT authorizing your sending IP addresses |
| `rp.postal.example.org` | A or AAAA, MX pointing to `postal.example.org` and the return-path SPF TXT |
| `postal._domainkey.rp.postal.example.org` | TXT with the public key from `postal default-dkim-record` in the web container |
| `routes.postal.example.org` | MX pointing to `postal.example.org` for direct forwarding to route addresses |
| Each sending domain | Publish the SPF and DKIM values from Postal, then configure DMARC. Add MX only where Postal should receive mail. |

Use **Routing** to connect incoming addresses to endpoints. Optional click and open tracking requires a [separate tracking proxy](https://docs.postalserver.io/features/click-and-open-tracking/) for `track.postal.example.org` and the tracking domains. IP pools are disabled. Keep the dashboard and secrets private.

## Management notifications

Invitations and password resets use a separate SMTP account. Stop Postal, edit the existing `data/config/postal.yml` and add a top-level `smtp` section alongside `version: 2`. Replace the examples with an account you control, restrict file access to UID 1000 and restart. Use a sender authorized by that account.

```yaml
smtp:
  host: smtp.example.org
  port: 587
  username: notifications@example.org
  password: "replace-with-the-account-password"
  from_address: notifications@example.org
  enable_starttls: true
  enable_starttls_auto: false
```

## Maintenance

Back up the complete app before upgrades. Restore `data/config` and `data/mariadb` together. Keep backups private. The former contains the signing key, TLS material, local settings and a first-run marker. The database holds all mail servers, message history, credentials and domain keys. Changing or removing the first account does not recreate it on restart. Review per-server retention limits regularly.

The package uses [Postal 3.5.0](https://github.com/postalserver/postal/releases/tag/3.5.0). AMD64 uses the published image pinned by digest. ARM64 builds the matching source revision with SHA-256 verification, Ruby 3.4.13 and the upstream lockfile. Docker caches the native build. Both use MariaDB 11.8.10. A setup container applies migrations and creates the first account before the web, worker and SMTP services start. Those services run as UID 1000 with read-only configuration. The database network exposes no host port.

[Postal documentation](https://docs.postalserver.io/) · [Source and MIT license](https://github.com/postalserver/postal/tree/3.5.0) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
