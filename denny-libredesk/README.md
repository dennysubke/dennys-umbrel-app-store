# LibreDesk on Umbrel

[LibreDesk](https://libredesk.io) brings customer email, live chat and WhatsApp conversations into one team inbox. Use private notes for handoffs, save replies as macros and track response times in Reports.

## First sign-in

1. Open LibreDesk from Umbrel over HTTPS. On the first visit, read the sign-in guide and select **Continue to LibreDesk**.
2. Enter **System** in the email field, including the capital S.
3. In the password field, type **`Ld1!`** and paste the app password shown by Umbrel immediately after it, without spaces. The four-character prefix supplies the character types LibreDesk requires. Use the app password from LibreDesk's credentials in Umbrel, never your Umbrel account password.
4. In **Admin → General**, check your time zone and the root URL. The package sets the URL to the local HTTPS address, usually `https://umbrel.local:28420`. Update this setting and the favicon URL if you change the hostname or use a custom domain.
5. Connect your support mailbox in **Admin → Inboxes** using your provider's IMAP and SMTP details. Configure outgoing notification email before inviting agents or using password reset emails. Create individual agent accounts for daily use.

When you're signed in, the guide opens your assigned conversations automatically. You can also bookmark the app's root URL. A changed password takes effect on its own, without the prefix. If you need to reset the System password, use the app terminal for the **web** container and run `./libredesk --set-system-user-password`. This signs out existing System sessions.

## Access and channels

Keep **Require Umbrel login** enabled for private use. Only the Umbrel HTTPS gateway exposes the web app. PostgreSQL, Redis and the internal HTTP listener have no published ports. The web service can reach your mail provider.

The local installation can receive email via IMAP without a public URL. Website chat, public help articles, customer surveys, external API clients and WhatsApp callbacks need access from outside the Umbrel login screen. Plan a public HTTPS domain, WebSocket forwarding and access controls before connecting them. Configure the root URL and allowed widget domains for that deployment. WhatsApp needs a business number and the Meta Cloud API. Do not forward the database, Redis or internal app port.

In Umbrel's app settings you can set the session lifetime and control LibreDesk's filtering of outbound webhooks, OIDC discovery and AI requests. Private destinations are blocked by default for these requests. Review which services your administrators can reach before allowing local integrations. AI and messaging providers receive the content you send through them.

## Data and updates

| Directory | Contents |
| --- | --- |
| `data/postgres` | Conversations, users, configuration, help articles and file records |
| `data/uploads` | Attachments, avatars and other uploaded media |
| `data/redis` | Redis persistence, including sessions |

Stop the app before a manual backup and keep all three directories together. Retain the recovery information for the original Umbrel. Database and Redis passwords and the 32-character encryption key for stored credentials are derived separately from that installation. Moving only the data to a different Umbrel seed can prevent sign-in and decryption of saved credentials.

The official images are pinned by digest for AMD64 and ARM64. Setup uses LibreDesk's idempotent installer and upgrader before the web service starts. It keeps existing accounts, passwords and custom URLs. Never run a plain `--install` on an existing database.

[Upstream release](https://github.com/abhinavxd/libredesk/releases/tag/v2.10.0) · [Installation guide](https://docs.libredesk.io/getting-started/installation) · [Report a package issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The icon uses the [LibreDesk PWA mark](https://github.com/abhinavxd/libredesk/blob/v2.10.0/frontend/public/images/pwa-icon-512.png) on a green background. The gallery shows a local instance with fictional support data. See [LICENSE](LICENSE).
