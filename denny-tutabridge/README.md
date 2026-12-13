# TutaBridge

A self-hosted IMAP and SMTP bridge for Tuta Mail

TutaBridge lets one Tuta mailbox work with desktop mail clients. The browser manages the service. Your clients connect to two separate mail ports. This is an unofficial community beta for umbrelOS 2.0.1. Real mail delivery, session resumption and the two client guides still need testing with approved test accounts. The project is independent of Tuta.

## First use

1. Use a trusted private network with working local name resolution. Reserve a stable private IPv4 address for Umbrel. Check TCP 8986, 19993 and 19465 on this host. No router forwarding is needed. The package refuses to publish the mail ports without a private address.
2. Install the local Umbrel HTTPS authority from the verified Umbrel settings on each client. Match its fingerprint over a trusted channel. Open the dashboard link, normally **https://umbrel.local:8986**. Keep the actual Umbrel name, including any numeric suffix. Never sign in over HTTP or bypass a certificate warning.
3. Enter the app password from **Default credentials**. The app uses its own administration session. In **Live** enter the Tuta account email and its password, then a six-digit TOTP code when asked. Security keys are unsupported. Closing the browser leaves the mail bridge running.
4. In **Connect**, download the separate mail CA through that trusted HTTPS session. Verify its SHA-256 fingerprint against the copy at data/bridge/config/tutabridge/ca.pem on the server. Import only the public CA into trusted client profiles. Never copy a private key. Use **Show** to get the bridge password. Only that password belongs in mail clients.

| Service | LAN port | Destination | Security |
| --- | ---: | --- | --- |
| Administration | 8986 | Umbrel proxy to private web port 8443 | HTTPS via Umbrel |
| Incoming IMAP | 19993 | 1143 TCP | Implicit SSL/TLS |
| Outgoing SMTP | 19465 | 1025 TCP | Implicit SSL/TLS |

Use the host from **Connect** and your full Tuta email on both servers. Never select STARTTLS. The proxy handles browser traffic only. Its private connection to the app is HTTP. The app does not expose a second web port. Anyone on the LAN can reach the app's sign-in page. Trust the host and all other services sharing its HTTPS hostname because browsers send cookies across ports.

**Thunderbird.** Import the verified mail CA through Certificate Manager → Authorities. Add an existing account manually, choose IMAP, set both hosts and ports, choose SSL/TLS and normal password, and check authentication in Outgoing Server. Retest and save.

**Apple Mail on macOS.** Import the verified CA into Keychain Access and trust it for SSL. Choose Add Account → Other Mail Account → IMAP. In Mail → Settings → Accounts → Server Settings, turn off automatic management for both servers. Enter both ports, select TLS/SSL and Password and fill the outgoing credentials too. Stop if your setup wizard cannot accept these settings.

## Operation

- Live shows connection activity. For manual reconnection use Stop then Start. The app attempts to resume a configured account once at startup. A revoked session requires a fresh Tuta sign-in. If the service rejects an old client version, update the app.
- Stop before changing sync settings or regenerating the bridge password. After rotation update both client passwords. Sign out after use.
- Backup produces readable EML files in a ZIP. Leave room for both copies plus 256 MiB. The link is restricted to the same administration session for 15 minutes. Protect the download separately.
- For a full recovery copy **all** of data/bridge while the app is stopped. Encrypt the backup. Configuration, cache, index, signing key, mail credentials, session and passphrase-free GPG key share this volume. Full access to it permits recovery of the session. Messages are decrypted on this server.
- Use Umbrel updates with the same app ID, host and data. For recovery stop the app, restore the matching version and entire offline snapshot with UID/GID 1000 and private permissions, then verify both certificate chains and the mailbox. Never run two instances over one volume. An email ZIP cannot restore the app.

## Distribution

The [web build](https://github.com/dennysubke/tutabridge/tree/b25d721ff5eb2010adc810efa2e5de89f3d72966) runs from the digest-pinned multi-architecture image. The container runs as UID/GID 1000 with a read-only root. The private network keeps the proxy connection separate from the published mail ports.

## Project links

[Installable package](https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-tutabridge) · [Web source and setup](https://github.com/dennysubke/tutabridge/blob/web-server/docs/WEB.md) · [Acceptance plan](https://github.com/dennysubke/tutabridge/blob/web-server/docs/WEB-ACCEPTANCE.md) · [Original project](https://github.com/spartanz51/tutabridge) · [License](https://github.com/dennysubke/tutabridge/blob/web-server/LICENSE)
