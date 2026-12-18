# WanderGrid on Umbrel

[WanderGrid](https://github.com/SamerBerjawi/WanderGrid) brings your itinerary, flight history and time off into one calendar. Plan a trip with other members, compare the cost of different routes and keep your own tickets with the booking.

## First visit

1. Open WanderGrid from Umbrel. With the default local hostname, the address is [https://umbrel.local:4921](https://umbrel.local:4921). Follow Umbrel’s instructions to trust its local certificate. Creating trips and installing the web app use browser features that require a secure connection.
2. Enter your name, email and a unique password. Select **Create administrator**. Save the password in your password manager. The demo option uses the first account for sample data, so skip it when setting up a real workspace.
3. Open **Settings → Members** to add travellers. Public sign-up is closed by default after setup. Umbrel login protects the web interface as well. If you choose to turn off **Require Umbrel login** for other members, create the administrator first and keep public sign-up closed.
4. Create a trip with a destination and dates. Add a stay, a flight or a train journey. You can attach a ticket to the trip and check your leave balance on the calendar.

## Calendar subscriptions

Copy your personal subscription link from the calendar into a calendar client that can reach Umbrel and trusts its certificate. The client can retrieve the feed without an Umbrel session. Keep the URL private. Anyone who has it can read the events you selected. Replace the link inside WanderGrid if you shared it by mistake, then update your clients.

Leave **PUBLIC_URL** empty in Umbrel’s app settings to use the incoming address. If you have a separate HTTPS domain, enter its origin there for trip links and integration callbacks. This setting does not configure remote access. **SESSION_TTL** sets the lifetime of new WanderGrid sign-ins and defaults to 24 hours.

## Data and backups

| Directory | Contents |
| --- | --- |
| `data/postgres` | Accounts, password hashes, itineraries, flights, leave, settings and file metadata in PostgreSQL 15 |
| `data/attachments` | Original tickets, booking confirmations, journal photos and activity files |
| `data/areas` | Optional, prebuilt 3D city areas mounted read-only |

Back up the complete app in Umbrel. Keep the database and attachments from the same point in time. Stop the app before manually copying its data directory. A database dump or the JSON export alone omits the original attachments. The JSON export also omits account passwords. See the [backup and recovery notes](https://github.com/SamerBerjawi/WanderGrid/blob/069a4fc3d55afafb602653793d2886aae5769dd0/docs/OPERATIONS.md) for the differences between formats.

## Connections and privacy

No external account or API key is required to start planning. Map tiles, place searches, routing, weather, holiday and flight lookups can contact outside providers and share relevant locations or flight details. Add optional keys under **Settings → Integrations**. The optional city area builder is not bundled. Services that send webhooks need an independently reachable endpoint.

Only Umbrel serves the web port. The app runs as UID 1000 with a read-only root filesystem. PostgreSQL is on its own internal network. Umbrel derives different credentials for database administration, the application role and session signing. The application role can create its tables but has no PostgreSQL superuser privileges.

## Package details

The upstream container reports **1.2-261215.2**. This package pins [the December 15 build](https://github.com/SamerBerjawi/WanderGrid/commit/069a4fc3d55afafb602653793d2886aae5769dd0) by its multi-platform digest for Linux AMD64 and ARM64. It includes attachment storage and the closed registration default introduced after 1.2.1.

[Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-wandergrid) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/SamerBerjawi/WanderGrid/issues)
