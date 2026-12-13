# Miniflux on Umbrel

A minimalist reader for RSS, Atom and JSON feeds

## Start reading

1. Install Miniflux from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate on your device, then open the app from the dashboard. The usual address is `https://umbrel.local:8970`.
2. Sign in as `admin` with the password under **Default credentials** in Umbrel. Change your password in **Settings → Authentication**. You can rename the account here too. Umbrel continues to display the original credentials.
3. In **Feeds → Add feed**, enter a website or feed URL and select **Find a feed**. To move from another reader, choose **Feeds → Import** and select its OPML file. Use **Refresh all feeds in the background** to fetch new articles right away.
4. Open **Unread** and select an article. Press **j** or **k** to move between entries and **f** to toggle a star. Press **?** for all shortcuts. For short excerpts, try **Fetch original content**. Results depend on the publisher’s page.

## Read on another device

Miniflux handles sign-in for browsers and [compatible apps](https://miniflux.app/apps.html). Use the same HTTPS address on a device that can resolve the Umbrel hostname and trusts its certificate. Some clients require a publicly trusted certificate. Keep the app on your trusted network.

- Add another reader under **Settings → Users**. Each account has its own subscriptions and reading history.
- Create a key under **Settings → API Keys** for clients that support Miniflux API tokens. Save the key when it appears. Miniflux shows it only once.
- For other clients, configure the corresponding protocol under **Settings → Integrations**. Use Miniflux credentials for feed clients and keep the Umbrel dashboard password private.

## Refresh, privacy and retention

Every five minutes, Miniflux checks which feeds are due. The minimum interval for a given feed defaults to 60 minutes. Adjust it in Umbrel’s app settings. Cache headers and publisher requests can delay a refresh. Miniflux keeps its default restrictions on fetching private network addresses.

The image proxy defaults to **all**, so Miniflux fetches remote article images for the browser. The publisher still sees requests from the server. Changing this setting can expose the reading device’s address to image hosts.

Miniflux normally clears read entries after 60 days and unread entries after 180 days, counted from import. Starred and shared entries are exempt from this cleanup. To save your subscription list, use **Feeds → Export**. OPML contains subscriptions and feed settings. Back up the database to keep accounts, articles, stars and reading history.

## Backup and recovery

For a manual backup, stop Miniflux in Umbrel and copy the entire app data directory, including `data/postgres` and `data/setup`. Restore both together while the app is stopped and preserve ownership and permissions. Keep the backup private. Restore it with the same Umbrel secrets and PostgreSQL major version. Record custom Umbrel settings separately.

To reset a forgotten password, run the following command in the Umbrel host terminal. Enter the current username and a new password at the prompts.

```sh
sudo docker exec -it denny-miniflux_web_1 miniflux -reset-password
```

## Package details

The package pins the official [Miniflux 2.3.6](https://github.com/miniflux/v2/releases/tag/2.3.6) and PostgreSQL 17.12 images by multi-architecture digest for AMD64 and ARM64. PostgreSQL uses a private network and gives Miniflux a dedicated database role. Only the Umbrel proxy connects to the shared app network.

The PostgreSQL initializer requests admin creation only for a new database. A separate setup container runs migrations and completes that request before the web server starts. Renaming or deleting the initial account does not recreate it on restart. The web service runs unprivileged with a read-only root filesystem and receives no initial admin password.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-miniflux) uses example feeds in Miniflux. The sample article features [Earthrise](https://www.nasa.gov/image-article/earthrise-by-nasa-astronaut-bill-anders/), photographed by Bill Anders for NASA on Apollo 8. The [icon](https://github.com/miniflux/v2/blob/2.3.6/internal/ui/static/bin/icon-512.png) comes from the [Apache-2.0 licensed project](https://github.com/miniflux/v2/blob/2.3.6/LICENSE).

[Documentation](https://miniflux.app/docs/) · [Source code](https://github.com/miniflux/v2) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
