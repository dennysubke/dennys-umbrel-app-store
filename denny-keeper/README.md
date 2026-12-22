# Keeper.sh on Umbrel

Keep a meeting, school run or appointment from turning into a double booking. Choose which calendars should receive a copy of each event and which details the copy should show.

## First launch

1. Open Keeper.sh from Umbrel and trust Umbrel’s local HTTPS certificate on your device. With the default hostname, the address is [https://umbrel.local:28403](https://umbrel.local:28403).
2. Keep **Require Umbrel login** enabled. Click **Sign up**, choose a username and save a unique password. Registration stays open behind Umbrel’s login. Local accounts have no email password reset.
3. Choose **Add a calendar**. Use an app-specific password for iCloud or Fastmail. For an iCal or ICS link, paste the subscription URL. These subscriptions are read-only sources.
4. Choose a destination calendar and review the sync settings. Start with one test event. For example, copy a personal appointment into a work calendar as **Busy** and leave its name, location and notes private.

Changes to a source can update or remove copies on the destination. Back up important calendars at the provider before enabling sync. The self-hosted edition includes the Pro features without a subscription.

## Optional providers

Use the app settings in Umbrel and restart Keeper.sh after saving changes. Only enter credentials on a trusted Umbrel. People with access to administrator settings can see those values.

- **Local CalDAV or ICS**. Private network destinations are blocked by default. In `PRIVATE_RESOLUTION_WHITELIST`, allow only the specific calendar host, including the port if the URL has one. Separate multiple entries with commas. The hostname must resolve inside the container.
- **Google Calendar and Microsoft Outlook**. Register your own OAuth web app with each provider you use. Supply its client ID and secret in Umbrel’s app settings. Configure an HTTPS origin that your provider accepts and that your browser can reach. The local `.local` address generally cannot be used for Google OAuth. If using a custom address, set `BETTER_AUTH_URL` to that origin without a trailing slash and open Keeper.sh there. This setting does not provision DNS, TLS or a reverse proxy.

Append these paths to the same origin when registering redirect URIs.

| Provider | Calendar access | Optional social login |
| --- | --- | --- |
| Google | `/api/sources/callback/google` | `/api/auth/callback/google` |
| Microsoft | `/api/sources/callback/outlook` | `/api/auth/callback/microsoft` |

For scopes and Microsoft tenant settings, see the [upstream instructions](https://github.com/ridafkih/keeper.sh/tree/v2.34.16#prerequisites). The usual sync schedule uses outbound requests. No router port forwarding is required.

## Feeds and integrations

Use **iCal Feeds** to choose calendars and privacy settings for each subscriber. The secret URL can be read by anyone who has it. Only share it with intended readers whose devices can reach Umbrel and trust its certificate. Deleting a custom feed invalidates its link.

Umbrel protects the dashboard, sign-up, API token management and the browser consent screen. Calendar readers with a secret feed link, REST clients with an API token and MCP clients using OAuth can connect without an Umbrel browser session. The gateway also permits the OAuth discovery, registration, token and revocation endpoints needed by those clients. MCP agent feedback is disabled.

- Create a token under **Settings → API Tokens** and use it as a bearer token for [the REST API](https://github.com/ridafkih/keeper.sh/tree/v2.34.16#rest-api) at `/api/v1`.
- Point a compatible MCP client at `/mcp` on your Keeper.sh origin. Sign in through the browser to authorize access. Review requested permissions carefully. A client with write access can change or delete events.

## Storage and recovery

The [2.34.16 standalone image](https://github.com/ridafkih/keeper.sh/releases/tag/v2.34.16) is pinned by its Linux AMD64 and ARM64 image index. Keeper.sh, its background services, PostgreSQL 17 and Redis share one container on a dedicated network. Only Umbrel publishes the web port. PostgreSQL and Redis listen on loopback.

Umbrel stores the database under `data/postgres` and derives separate database, session and CalDAV encryption keys from its seed. Retain the original Umbrel recovery information and back up the app and provider settings. Stop the app before copying files manually. A database copy alone cannot recover the encryption key. The Redis queue is temporary and sync resumes on startup.

[Source code and logo](https://github.com/ridafkih/keeper.sh/tree/v2.34.16) · [License](LICENSE) · [Copyright notice](NOTICE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-keeper) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
