# Mailpit on Umbrel

[Mailpit](https://github.com/axllent/mailpit) gives your development apps a shared test inbox. It captures the messages they send and stores them locally. SMTP relay and forwarding are disabled.

## Try it

1. Open Mailpit from Umbrel. Trust your Umbrel's local HTTPS certificate if prompted. Keep **Require Umbrel login** enabled. Mailpit needs no additional account.
2. In your development app, replace the outgoing mail server with the settings below. Use your Umbrel's private IPv4 address, even when your development app runs in a container.
3. Trigger a signup email to `alex+signup@example.test`. Keep Mailpit open and watch for the new message. Search for `tag:signup` to see only that test run.
4. Open the message to compare its HTML and plain text, try the mobile preview, or inspect the headers and attachments. **HTML Check** highlights features that some mail clients may ignore.

| Setting | Value |
| --- | --- |
| SMTP host | Your Umbrel's private IPv4 address |
| SMTP port | 1025 (TCP) |
| Authentication | None. Leave both credentials empty |
| TLS and STARTTLS | Off |
| Inbox | Open Mailpit from Umbrel, usually at https://umbrel.local:8025 |

To send a first test from a computer on the same LAN, substitute the correct private address in this example.

```sh
printf 'From: Demo <demo@example.test>\r\nTo: alex+signup@example.test\r\nSubject: Welcome to the demo\r\n\r\nYour signup works.\r\n' |
  curl --noproxy '*' --url smtp://192.168.1.50:1025 \
    --mail-from demo@example.test --mail-rcpt alex+signup@example.test --upload-file -
```

## Access and privacy

- The private SMTP receiver accepts unencrypted mail without a password. Anyone with network access to TCP 1025 can submit messages. Use a trusted network and synthetic data. Never forward the port to the internet or enter production credentials.
- The package selects a private IPv4 address, preferring the one on the default route. If none is available, SMTP listens on the Umbrel host's loopback address only. Restart the app after a LAN address change.
- Umbrel protects the web interface, live updates and REST API together. Scripts calling the API through the gateway need an authenticated Umbrel session. Keep the inbox private because it may contain reset links, codes and attachments.
- Remote stylesheets and fonts are blocked by default. External images in messages can still load. Running **Link Check** can contact the listed destinations, so inspect links before checking them.

## Storage and settings

Mailpit stores messages and attachments in SQLite under `data/mailpit`. The app periodically deletes messages older than seven days and trims the inbox to the newest 500 messages. The 10 MB limit applies to the complete encoded message. Change these limits in Umbrel's app settings. Reducing either retention limit can delete existing messages. Stop the app before copying the data folder manually.

The official image runs as UID and GID 1000 on its own Docker network. Only SMTP is published directly. The root filesystem is read-only, with persistent storage under `/data` and temporary space under `/tmp`. The 256 × 256 icon uses the [upstream Mailpit mark](https://github.com/axllent/mailpit/blob/v1.35.1/server/ui/mailpit.svg) on a dark background. See [LICENSE](LICENSE).

[Release notes](https://github.com/axllent/mailpit/releases/tag/v1.35.1) · [Mailpit documentation](https://mailpit.axllent.org/docs/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
