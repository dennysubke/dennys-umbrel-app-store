# Castopod on Umbrel

A podcast hosting platform with RSS feeds and listener analytics

## First sign-in

1. Open Castopod on the Umbrel dashboard. Use the local hostname on the Umbrel certificate, usually `https://umbrel.local:8041/cp-admin`. Trust the Umbrel local certificate on the device you use to sign in.
2. Enter `admin@castopod.invalid` and the password under **Default credentials** in Umbrel. Setup creates the owner before the web server starts. You can go straight to the dashboard.
3. Go to **My account → Change my password**. Save your new password in a password manager. Umbrel continues to show the original credentials.
4. Choose the address of your podcast before creating or importing a show. You can stay on your LAN or use a public hostname.

No other Umbrel app is required. Castopod handles sign-in. Anyone who can reach the app can access published shows, feeds and audio. Keep sensitive recordings off the server. Installing the app does not set up public DNS or open router ports.

## Choose a permanent address

**Home network.** Leave `CASTOPOD_PUBLIC_HOST` blank. Other devices need local name resolution and must trust your Umbrel certificate. Some podcast clients only accept certificates issued by public authorities.

**Public podcast.** Use a dedicated hostname with a publicly trusted certificate on HTTPS port 443. Forward the whole site through a reverse proxy to the Castopod HTTPS port on Umbrel. Trust the Umbrel CA for that connection. Keep the Umbrel dashboard and database private. Allow large audio uploads, byte-range requests, RSS, and ActivityPub discovery under `/.well-known/`.

Enter only the hostname, for example `audio.example.org`, in **Umbrel → Castopod → Settings → CASTOPOD_PUBLIC_HOST**. Save, wait for the restart and use `https://audio.example.org/cp-admin` to sign in. The website, feed and media links share this address. Test the feed and play an episode from another network before submitting the show to directories.

Use a permanent domain from the start. Changing the setting later cannot transfer existing followers or rewrite links in other people's podcast players. Clearing the setting returns the app to its LAN address.

## Publish an episode

Create a podcast with a unique handle and a square JPEG or PNG cover of at least 1400 × 1400 pixels. Choose the language, category and owner details. Review whether your contact email should appear in the feed. Publish the show, then add an MP3 or M4A file, write the episode notes and choose a publication time. The app includes a scheduler that runs once a minute.

The show page is at `/@handle`, with its RSS feed at `/@handle/feed.xml`. For example, a show with the handle `northsea` uses `https://audio.example.org/@northsea/feed.xml`. Submit the feed to each directory you want to use.

## Administrator address and email delivery

The initial address has no mailbox. Set `CASTOPOD_ADMIN_EMAIL` in Umbrel to an address you control, then sign in with that address and your existing password. Leaving this setting empty preserves the last address. Use a unique address and confirm that you can sign in before relying on recovery emails.

For email invitations and sign-in links, configure the following settings together. Use a dedicated SMTP password and test delivery with your own mailbox.

| Setting | Purpose |
| --- | --- |
| `CP_EMAIL_SMTP_HOST` | Outgoing mail server |
| `CP_EMAIL_FROM` | Sender address authorized by your provider |
| `CP_EMAIL_SMTP_USERNAME`, `CP_EMAIL_SMTP_PASSWORD` | SMTP credentials |
| `CP_EMAIL_SMTP_PORT`, `CP_EMAIL_SMTP_CRYPTO` | Usually 587 with tls, or 465 with ssl |

## Storage and maintenance

Stop Castopod before a manual backup. Copy `data/mariadb` and `data/media` together and keep the Umbrel recovery material and app settings safe. Restore both directories from the same backup with their ownership and permissions intact. MariaDB holds accounts, show metadata, schedules and analytics. The media directory holds the original audio, artwork and generated files. Redis is a disposable cache.

The package pins the official Castopod, MariaDB and Redis images by multi-architecture digest. The web service runs as the image's non-root user. The database and cache use an internal Docker network. Startup applies migrations and provisions an owner only if none exists. The web installer is disabled. The original task scheduler runs under s6.

[Project](https://github.com/ad-aures/castopod) · [Docker documentation](https://docs.castopod.org/main/en/getting-started/docker/) · [License](https://github.com/ad-aures/castopod/blob/main/LICENSE.md)
