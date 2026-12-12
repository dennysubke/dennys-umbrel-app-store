# Fredy on Umbrel

A home search assistant that alerts you to new listings

## Set up a search

1. Install **Fredy** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open it from the dashboard. Sign in as `admin` with the password under **Default credentials** in Umbrel.
2. On a supported property site, choose a location, price range and other filters. Copy the full URL of the results page. Fredy needs the search URL, not a link to one flat.
3. In **Jobs**, create a job and add the search URL. You can group searches from several sites in one job. Add any words you want to exclude, such as “Tauschwohnung”.
4. Configure a notification channel in Fredy and attach it to the job if you want alerts. Enable the job and save it. Check **Listings** for matches and star the ones you want to revisit.

A notification service may require its own credentials. Each portal controls access to its listings. Availability can vary, and checking more frequently can lead to rate limits. Respect each portal’s terms.

## Access and privacy

Open the HTTPS address in your Umbrel dashboard. Keep Umbrel login enabled. External RSS or MCP clients that cannot sign in to Umbrel may be unable to connect. If you change the Fredy password, keep the new one. Umbrel continues to show the original password. If your Umbrel hostname changes, update the base URL in Fredy’s administration settings so links in notifications keep working.

Usage analytics are off on fresh installs. Fredy contacts property portals and checks GitHub for releases. Maps, travel times and connectivity lookups can send addresses or coordinates to external providers. Your chosen notification service receives the alerts you configure.

The SQLite database in `data/db` holds accounts, searches, results, attachments and notification settings. The `data/conf` directory holds Fredy’s configuration. Protect your backups and logs. A requested password reset code appears in the app logs.

## Package details

The [upstream image](https://github.com/orangecoding/fredy/pkgs/container/fredy) runs on AMD64 and ARM64. A setup container with networking disabled uses Fredy’s migrations and password hashing before the web server starts. Only a new database receives the initial account and settings. The web service runs as UID 1000 on its own Docker network. Umbrel serves port 9997 and forwards to internal port 9998. Browser searches share the upstream 1 GiB memory limit.

Both image variants correspond to the [32.0.1 release](https://github.com/orangecoding/fredy/releases/tag/32.0.1). Its [package metadata](https://github.com/orangecoding/fredy/blob/32.0.1/package.json) still says 32.0.0, so Fredy may show that number and offer an update. This version can also show placeholders for the guided tour’s example pictures. The gallery uses those illustrations as saved previews in a sample database.

[Fredy](https://fredy.living/) by Christian Kellner · [Source and license](https://github.com/orangecoding/fredy/blob/32.0.1/LICENSE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
