# Mixpost Lite on Umbrel

A social media scheduler with a calendar and post previews

## Create your account

1. Install **Mixpost** from Denny’s Umbrel App Store. The first start initializes MySQL and may take a few minutes. Trust the Umbrel HTTPS certificate on your device.
2. Keep **Require Umbrel login** enabled. Open Mixpost from Umbrel or go to [the local app](https://umbrel.local:14445/). If you renamed your device, substitute its hostname.
3. On **Installation**, enter your name, email and a unique password. Mixpost uses your browser’s time zone. Verify it in the settings before scheduling a post. The first account closes the installer.
4. Save your password in a password manager. This package has no outgoing mail server, so email recovery is disabled. You can enable two-factor authentication in Mixpost. Store the recovery codes separately.

Try **New post** with a photo from **Media Library** and save a draft. You can edit drafts before connecting an account. Publishing requires a connection to a supported network.

## Connect a social account

Mixpost Lite supports Facebook Pages, X, Mastodon, Bluesky and Pixelfed. Instagram and LinkedIn require a different edition. Check the [service setup guides](https://docs.mixpost.app/services/) for credentials, permissions and any API fees.

1. If your provider needs a public address, set up a dedicated HTTPS hostname for this app. Route it to the Umbrel app port, preserving the public Host header. Only publish the app after creating your account. Never expose the Umbrel dashboard, MySQL or Redis to the internet.
2. In Umbrel’s settings for Mixpost, set **APP_URL** to that origin, for example `https://social.example.com`. Omit paths and trailing slashes. This setting does not configure DNS, a certificate or a tunnel. Reset it to use the local address again.
3. Open Mixpost at the address you configured. In **Admin → Services**, configure the provider and copy the exact callback URL into its developer console when requested. Use the same hostname throughout authorization. For Bluesky, generate a key in the service form, save it and enable the service. In **Accounts**, add the account and approve the connection.

Bluesky uses OAuth. Its servers need to reach `/bluesky/oauth/client-metadata.json` and `/bluesky/oauth/jwks` over public HTTPS. These are the only exceptions to Umbrel login. They serve public information only after you enable and configure Bluesky. Browser callbacks, drafts and local media remain behind Umbrel login by default. Some reverse proxies or access policies may block the callback or the metadata requests.

## Data and backups

- The official Mixpost image includes the web server, the scheduler and the Horizon queue workers. The app uses MySQL 8.4 and Redis 7.4 on a private network. The three images are pinned by digest for AMD64 and ARM64.
- Back up the entire app with Umbrel. `data/mysql` contains your account, service settings and posts. `data/storage` contains media, and `data/redis` holds queued work and sessions. Logs in `data/logs` are excluded from backups. Protect backups like account credentials.
- Keep your Umbrel recovery information safe. The encryption key and separate service passwords are derived from Umbrel’s installation secrets. Restoring only the files on an unrelated installation can leave saved connections unreadable.
- After restoring, review the queue and the calendar before reconnecting providers to avoid sending old posts. Keep Umbrel running and connected to the internet at scheduled publishing times.

[Mixpost Lite](https://github.com/inovector/mixpost/tree/3.0.1) · [Docker guide](https://docs.mixpost.app/lite/installation/docker/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
