# RSSHub on Umbrel

[RSSHub](https://github.com/DIYgod/RSSHub) converts supported web pages into feeds. A route tells RSSHub which source and section to fetch. This community package adds a local route browser, a headline preview and a manager for private subscription links. Bring your own feed reader.

## Subscribe to your first feed

1. Install **RSSHub** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open the app from your dashboard, normally at [umbrel.local:1200](https://umbrel.local:1200). Keep **Require Umbrel login** enabled. There is no second account.
2. In **Explore**, search for NASA, choose **Astronomy Picture of the Day** and click **Preview**. You can set a maximum number of items, filter the title by a word or phrase and choose RSS, Atom or JSON Feed. Changing these settings clears the preview.
3. Select **Save feed**. In **My feeds**, choose **Copy link** and paste the complete URL into the subscription screen of your reader. Readers check for updates on their own schedules.
4. To stop sharing a feed, click its trash icon and confirm **Revoke link**. Saving that feed again creates a fresh link. Items your reader already downloaded remain in that reader.

## More sources

| Route | Feed |
| --- | --- |
| `/apple/design` | Apple design updates |
| `/hackernews/index` | Front-page stories from Hacker News |
| `/nasa/apod` | NASA Astronomy Picture of the Day |
| `/rsshub/routes/en` | New RSSHub routes |

Choose **Create feed** to paste a route from the [RSSHub documentation](https://docs.rsshub.app/). Enter the path beginning with a slash. Replace example parameters with your own values. For example, try `/hackernews/show` for Show HN. Preview shows up to 20 headlines. The item limit also applies to the actual subscription. RSSHub’s ordinary feed paths work in a browser signed in to Umbrel. Use the link from **My feeds** for a reader.

Routes come from the installed engine. Some publishers limit access or change their pages. A lock marks routes whose metadata lists extra configuration. The package ships without publisher credentials and some routes require separate setup beyond its settings. Keep cookies, passwords and API keys out of routes. Try another public source if a preview fails.

## Reader access and privacy

- Your reader must be able to reach the address you used to open RSSHub. A reader running on a server makes requests from that server. It may have different DNS, certificate or local-network restrictions from your browser. Use a reachable hostname and trust the Umbrel HTTPS certificate on the reader. Keep certificate verification enabled.
- Treat each subscription URL like a password. Only the exact saved link works without an Umbrel session. Anyone who obtains it can read that feed. Keep links out of screenshots, logs and public services. If you shared one accidentally, revoke it.
- Restrict access to trusted users. RSSHub makes network requests for the routes you select, sometimes using Chromium. The manager sends only the saved route and an optional cache validator to the engine. Readers cannot change a saved route by appending query parameters.
- SQLite stores feed names, routes, formats and random link tokens under `data/feeds`. Protect backups. Restoring an older backup can restore links revoked since that backup. Check **My feeds** after a restore.
- RSSHub caches results in memory for five minutes by default. Change **CACHE_EXPIRE** in Umbrel app settings to adjust the interval in seconds. A restart clears the cache and preserves subscriptions.

## Package details

The [December 20, 2026 build](https://github.com/DIYgod/RSSHub/commit/f876ddc964ee12685773c3324f113f38ad5a7df0) uses the official [Chromium image](https://hub.docker.com/r/diygod/rsshub) pinned by source revision and multi-platform digest. Both services reuse that image on AMD64 and ARM64. The engine runs upstream RSSHub unchanged. The separate web service runs the Node.js companion in this directory with no additional dependencies. Only the companion mounts the subscription database. Both services run unprivileged on a dedicated network. No raw container ports are published.

The RSSHub mark comes from [RSSHub](https://github.com/DIYgod/RSSHub/blob/f876ddc964ee12685773c3324f113f38ad5a7df0/public/logo.svg) under [AGPL-3.0](https://github.com/DIYgod/RSSHub/blob/f876ddc964ee12685773c3324f113f38ad5a7df0/LICENSE). Source icons are from [Simple Icons 16.41.0](https://github.com/simple-icons/simple-icons/tree/16.41.0), CC0. Trademarks belong to their respective owners.

Report package or companion problems in the [community store](https://github.com/dennysubke/dennys-umbrel-app-store/issues). For a specific broken source, check [RSSHub issues](https://github.com/DIYgod/RSSHub/issues) and include only the public route.
