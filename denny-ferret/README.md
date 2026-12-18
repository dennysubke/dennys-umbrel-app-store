# Ferret on Umbrel

[**Ferret**](https://github.com/ferret-project/ferret) is a home inventory for things you own and places you keep them. A QR label can open the contents of a box. An item can hold its receipt, photos, warranty, maintenance schedule and loan history. Keyword search and insurance reports work without an AI service.

## First use

1. Install **Ferret** from Denny’s Umbrel Community Store. Open it from your dashboard over HTTPS, usually at `https://umbrel.local:18498`. Trust the Umbrel local certificate on each device before using the camera or passkeys.
2. While signed in to Umbrel, choose **Create an account** in Ferret. Use your own email and a unique password. The first account becomes the server administrator. It works without a mail server. Keep the password in a password manager.
3. Create a household, add a home under **Places**, then add a room and your first item. Try **QR labels** to print a label for a box.
4. Save the recovery key file below before uploading important documents.

## Backups and recovery

Ferret creates its own secrets on first start. The admin can check backups under **Settings → Server → Status**. Choose **Back up now** to make a snapshot and **Check** to test it. The app keeps the latest 14 nightly snapshots on the same device as the inventory. Copy backups to a separate device regularly.

Open **Settings → Server → Access → Keys** for key status. To export a passphrase-protected key file, run this on the Umbrel host while Ferret is running.

```sh
sudo docker exec -it denny-ferret_web_1 node dist/cli.js key export /backups
```

Choose a long, unique passphrase and keep it in your password manager. Copy the generated `ferret-key-*.json` from the app’s `data/backups` directory off the device. **Losing FILES_KEY makes encrypted uploads and snapshots unreadable.** The nightly snapshots exclude the server secrets.

| App directory | Container | Contents |
| --- | --- | --- |
| `data/ferret` | `/data` | SQLite database, uploaded files and private `secrets.json` |
| `data/backups` | `/backups` | Encrypted snapshots, file copies, signatures and any exported key files |

For a full offline copy, stop the app in Umbrel and save both directories with their ownership and permissions intact. Protect this copy because it includes the live keys. Restore both directories with Ferret stopped. To recover from a snapshot alone, use the [key recovery and restore guide](https://github.com/ferret-project/ferret/blob/2026.12.5/apps/docs/hosting/backups.md). Restore into an empty directory first and retain the original data until you verify the result. The Umbrel service is called `web`. A household’s **Download everything** ZIP contains readable data and needs separate protection.

## Accounts and optional services

The Umbrel login protects the web interface and account creation. Public sign-up is closed after setup. To add another user, give them access to Ferret through Umbrel, configure outgoing mail and invite them from your household. Invitations require email verification. Everyone who uses the browser interface needs both Umbrel access and a Ferret account.

In **Umbrel → Ferret → Settings**, configure only the services you need.

| Setting | Use |
| --- | --- |
| `PUBLIC_URL` | Defaults to your Umbrel’s local HTTPS hostname and port. Use the exact origin without a trailing slash for links and passkeys. This does not set up remote access. |
| `TRUSTED_ORIGINS` | Other trusted HTTPS origins for password login, separated by commas. Include the port. |
| `APPRISE_URL`, `MAIL_URL` | Address of your own [Apprise API](https://github.com/caronc/apprise-api) server and an [Apprise SMTP sender](https://github.com/ferret-project/ferret/blob/2026.12.5/apps/docs/hosting/email.md) for confirmation and password resets. Use a dedicated relay or app password. Settings can contain readable credentials. Only use a trusted provider. |
| `VAPID_SUBJECT` | A contact such as `mailto:admin@example.org` on your own public domain for push on Apple devices. |
| `CHAT_URL`, `CHAT_MODEL` | OpenAI-compatible endpoint and model for Ask Ferret. Matching inventory and document text may be sent to it. |
| `VISION_URL`, `VISION_MODEL` | Optional photo analysis. Configure these together. Images may be sent automatically to that endpoint. |

No mail or model server is bundled. Use endpoints reachable from the Ferret container. The built-in help is available under `/docs/`. To connect Paperless-ngx, open the household settings in Ferret.

## Integration details

The pinned [upstream image](https://github.com/ferret-project/ferret/pkgs/container/ferret) runs as UID/GID 1000 on Linux AMD64 and ARM64. Its root filesystem is read-only. Only the Umbrel gateway forwards traffic to its dedicated network on port 8787. The image provides its own health check. Ferret sees the gateway as one client for its login limits.

The gateway passes `/healthz`, `/api/v1/*` and `/mcp` to Ferret without an Umbrel login. Ferret requires a session or token to read private inventory. For scripts and MCP, create a short-lived, read-only key under **Household & settings → Claude & API** and supply it as a bearer token. Keep the key private. Use a client that trusts your HTTPS certificate. Only connect clients you trust with the household’s data.

[Upstream release](https://github.com/ferret-project/ferret/releases/tag/2026.12.5) · [Umbrel packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
