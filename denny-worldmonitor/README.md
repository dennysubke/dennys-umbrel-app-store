# World Monitor on Umbrel

This unofficial package runs the [World Monitor](https://github.com/koala73/worldmonitor) web dashboard, local API, relay and data importers. Elie Habib and the World Monitor contributors develop the software. This integration is independently maintained.

## First launch

1. Install the app and trust your Umbrel LAN certificate. Sign in to Umbrel, then open the app on port 7937. On a default installation the address is [https://umbrel.local:7937](https://umbrel.local:7937).
2. Pick a view or choose **Keep default view**. In **Settings → Panels**, select the feeds to display. Use **Layers** on the map to show weather alerts or natural events.
3. Allow a few minutes for the first imports. Refresh the page if you opened it before the feeds arrived. For a quick check, open [/api/bootstrap?tier=fast&public=1](https://umbrel.local:7937/api/bootstrap?tier=fast&public=1) on the same host while signed in.

Public sources work without a World Monitor account. Paid features, feeds with provider restrictions and services that depend on the hosted infrastructure may stay unavailable. A missing marker does not establish that an area is safe. Verify urgent information at the original source.

## Imports and optional providers

In the app's Umbrel settings, choose the import profile and interval. The relay has its own update schedule. The importer runs jobs one at a time and starts immediately after Redis is ready.

| Profile | What runs |
| --- | --- |
| `home` (default) | Earthquakes, natural events, weather alerts, cryptocurrency and stock quotes, commodities, climate news and anomalies, aviation, economic calendar, sentiment and disease outbreaks. Additional jobs run when you configure their provider keys. |
| `full` | Loads the first five feeds, then starts the [upstream seeder loop](https://github.com/koala73/worldmonitor/blob/a6fdc7960e6c3701bd8806dda6f1de08d4bd389a/SELF_HOSTING.md#seeding-from-a-container). This includes hundreds of jobs, may use substantial resources and can take longer than the selected interval. |

The default interval is 30 minutes. Use 60 or 120 minutes to reduce requests. Individual sources can delay, throttle or reject a request. Check the seeders log and the last update time on the panel if something is missing.

Optional keys in Umbrel's app settings enable NASA FIRMS, Finnhub, FRED, EIA, AISStream, Cloudflare Radar and Aviationstack. Keys are stored in the app settings and passed to the relevant containers. Use restricted credentials and review usage limits before enabling a provider. Administrators with access to the host can read these values.

For optional AI features, supply an OpenRouter key or set the full OpenAI-compatible chat completions URL, model and API key. The endpoint must be reachable from the web container. A provider can receive news text and prompts and may charge for requests. The importer receives no AI credentials by default.

## Data and privacy

Only the Umbrel proxy faces the LAN. Umbrel login protects both the dashboard and the API. Internal services publish no host ports. The relay's optional external warm-up credential is intentionally unset. The dashboard fetches public news on demand. Some background warm-up requests can report 401.

The browser remembers your layout. Export settings from **Settings → Sync, import & export** before clearing browser storage. Redis stores a replaceable cache in `data/redis`, capped at 256 MB and excluded from Umbrel backups. App updates and restarts reuse this directory. The cap applies to Redis data, not total memory use.

Internet access is required. The server and browser contact external sources, including upstream services, map tiles, news outlets, embedded media and analytics. Review **Settings → Display → Product analytics** and disable unwanted media panels. The prebuilt images include external scripts. See [the upstream privacy notes](https://github.com/koala73/worldmonitor/blob/a6fdc7960e6c3701bd8806dda6f1de08d4bd389a/SELF_HOSTING.md#privacy-switches). Entering a paid desktop key enables requests to the World Monitor service on your account.

## Versions and support

The dashboard, Redis REST proxy and importers use the same [2.11.11 source snapshot](https://github.com/koala73/worldmonitor/tree/a6fdc7960e6c3701bd8806dda6f1de08d4bd389a) and immutable multi-architecture digests. The [2.11.11 release](https://github.com/koala73/worldmonitor/releases/tag/v2.11.11) predates the separate seeder image. Its relay image has 123 layers and fits within Docker overlay2 limits. The relay from the later snapshot has 129 layers. The cache uses Redis 7.4.12. The upstream project publishes its [source license](https://github.com/koala73/worldmonitor/blob/a6fdc7960e6c3701bd8806dda6f1de08d4bd389a/LICENSE) and [trademark policy](https://github.com/koala73/worldmonitor/blob/a6fdc7960e6c3701bd8806dda6f1de08d4bd389a/TRADEMARK.md).

For installation issues, [open a community store issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues). Remove credentials, tokens and personal details from logs first.
