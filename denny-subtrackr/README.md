# SubTrackr for Umbrel

Keep track of recurring costs, the next payment date and the last day to cancel. A monthly plan and an annual membership appear side by side in the dashboard totals.

## Getting started

1. Open SubTrackr from your Umbrel home screen. On a device named Umbrel the usual address is `https://umbrel.local:28392/`. Trust the Umbrel HTTPS certificate on each device. Leave **Require Umbrel login** on.
2. Open **Settings**. Choose your currency, language and date format. Set **Base URL** to the HTTPS address you use to open SubTrackr, including the port. Password recovery and calendar links use this address.
3. Choose **Add**. Enter the name, price, billing cycle and renewal date. To group expenses, use the plus button beside **Category**. You can leave the website field blank. Adding a website can send the provider’s domain to Google’s favicon service.
4. Open **Calendar** to check the next payment. Use **Analytics** to review your spending by category. To stop a renewal, enter the notice period and select **I plan to cancel this subscription**. You still need to cancel with the provider.

## Access and reminders

Umbrel protects the web interface from the first launch. SubTrackr’s login warning refers to its own optional password. Everyone who can open the app shares the same records. For an additional password, save your SMTP details under **Settings → Email Notifications** first, then turn on **Require Login** under **Security**. Save your credentials and check that recovery emails reach you.

Set your local time zone in Umbrel’s settings for SubTrackr, for example `Europe/Berlin`. The default is UTC. Configure email or a push destination such as ntfy or Gotify inside SubTrackr if you want reminders. Choose a provider you trust with subscription details. No notification service or exchange rate provider is configured on installation.

## Calendars and API clients

For a one-time export, download CSV, JSON or iCal from the signed-in interface. For a live calendar, enable **Calendar Subscription** in Settings and copy the private link into a compatible calendar app. The client must be able to reach your Umbrel and trust its certificate. Regenerate the link to revoke the old one.

Calendar links and the subscription, statistics and export endpoints under `/api/v1/` work without an Umbrel session. The feed is off by default and requires its secret URL when enabled. The API requires a SubTrackr key. Create one per client in Settings, send it via the `X-API-Key` header and delete unused keys. A key can change or delete records. Keep links and keys out of screenshots and logs.

## Backups and recovery

Stop SubTrackr before copying the whole `data/subtrackr/` directory, including `subtrackr.db` and any SQLite WAL and SHM files. Restore the directory while stopped, then start the app and check the dashboard and settings. Store the database on a local disk. Protect backups because they include saved notification credentials, calendar secrets and account settings.

## Package details

The [upstream image](https://github.com/bscott/subtrackr/pkgs/container/subtrackr) is pinned by digest for AMD64 and ARM64. SubTrackr runs as UID and GID 1000 with a read-only root filesystem on a dedicated network. Its internal port 8080 has no host binding. The package suppresses the web server’s request log because feed URLs contain secrets. Diagnostics still go to stderr.

[SubTrackr](https://github.com/bscott/subtrackr) by bscott and contributors is distributed under the [GNU AGPL v3](LICENSE.subtrackr). The icon uses the [upstream logo](https://github.com/bscott/subtrackr/blob/v0.8.2/web/static/images/logo.svg) on a full teal background. Gallery images show the running app with example subscriptions.

[Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/bscott/subtrackr/issues)
