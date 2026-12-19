# Mapforge on Umbrel

Plan a ride, mark stops on a walking tour or publish a venue map for an event. [Mapforge](https://mapforge.org) stores your maps, layers and uploaded photos on your Umbrel. Changes appear in other connected browsers as you draw.

## Open your first map

1. Install **Mapforge** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). Allow several minutes for the initial build. It downloads the pinned source, Ruby dependencies and system packages. Later starts reuse Docker’s build cache.
2. Open the app from the Umbrel dashboard. Trust the local Umbrel HTTPS certificate on each device. A machine named `umbrel.local` uses [https://umbrel.local:13043/my](https://umbrel.local:13043/my).
3. Copy the generated **Mapforge app password** from Umbrel and enter it on the **My maps** page. There is one local owner. You do not need an email address, an OAuth application or a routing key. Keep the owner password private.
4. Choose **Create map**. Give the map a name, add a marker or import a GPX track. Open **Your Maps** to find it again. Use a recent browser with WebGL 2 and hardware acceleration.

## Share a map

Send the viewing link for read-only access. The editing link allows changes, so only send it to people you trust. Both links require network access and a valid Umbrel session by default. Keep **Require Umbrel login** enabled. Disabling it also exposes guest map creation and any link-accessible content to people who can reach the app. Never send anyone your Umbrel password.

Use the same hostname and port when opening or sharing maps. A reverse proxy must preserve the original host, serve HTTPS and support WebSocket upgrades on `/cable`. A map link alone does not grant network access. The native µlogger client cannot pass the Umbrel login screen by itself.

## Map providers and privacy

Open the app settings on Umbrel to change the background for new maps or add a provider key. VersaTiles is the default. The editor works without extra keys. A key configured here is visible to the browser. Restrict its allowed origins and quota where the provider supports it.

| Setting | What it enables |
| --- | --- |
| `DEFAULT_MAP` | The initial basemap for a newly created map |
| `OPENROUTESERVICE_KEY` | [Walking, cycling and driving directions](https://openrouteservice.org/) |
| `PROTOMAPS_KEY` | Protomaps Light |
| `THUNDERFOREST_KEY` | Additional Thunderforest backgrounds |
| `INDOOREQUAL_KEY` | OpenStreetMap indoor data |

Browsers fetch map tiles, terrain and satellite imagery from external providers. Searches send text to Photon. Optional routing sends coordinates to openrouteservice. Overpass and Wikipedia layers can send the selected map area. See the [provider details](https://github.com/mapforge-org/mapforge/blob/v2026.12/docs/privacy.md). There is no IP geolocation database. Set the center yourself or allow the browser to use your current location. This package omits the recurring headless browser job for gallery thumbnails. Map cards use the built-in placeholder. Open a card to view the interactive map.

## Back up and restore

Use **Share** to export an individual map. Mapforge JSON keeps layers and styling. GeoJSON and GPX are useful in other mapping apps. Keep a separate backup of uploaded pictures.

For a full backup, stop Mapforge and copy both `data/mongo` and `data/uploads` from the app data root together. Preserve ownership and permissions. Restore both directories with Mapforge stopped on the same Umbrel and the same MongoDB version. Keep a copy of the previous data until you have opened a known map and photo. Umbrel derives the database and signing secrets from its seed. A different seed requires a database migration or export and import. Redis carries live updates and has no persistent state.

## Package details

The [v2026.12 release](https://github.com/mapforge-org/mapforge/releases/tag/v2026.12) provides a prebuilt image for AMD64 only. This community package builds [the verified source](https://github.com/mapforge-org/mapforge/tree/57c2b7204ad454d21e76f13c1010c5a939e8ede7) locally with Ruby 4.0.10. On ARM64 the build selects the native variants of the same four platform-specific gems. MongoDB 9.0.4 needs [compatible CPU instructions](https://www.mongodb.com/docs/manual/administration/production-notes/), including AVX on x86-64 or ARMv8.2-A or newer on ARM. Use a Pi 5 or newer for Raspberry Pi installations.

The top-level templates keep the [Dockerfile](Dockerfile.template), [login changes](owner.patch.template) and [database setup](mongo.js.template) in the set of files that umbrelOS refreshes during updates. The Docker context allowlist admits only the Dockerfile and the patch. No app data or runtime credentials go into the source archive.

Umbrel terminates HTTPS. Only its app proxy can reach the web service from the shared Umbrel network. MongoDB and Redis use a separate internal network and independent passwords. The web service has read and write access to the Mapforge database only.

Mapforge is copyright Thomas Schmidt and contributors, licensed under [AGPLv3](https://github.com/mapforge-org/mapforge/blob/v2026.12/docs/agpl-3.0.txt). The [community changes](owner.patch.template) add a password-protected owner login and a source download. The developer login stays off. Download the matching modified source, license and build files from the login screen or the project links in the footer.

The [store gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-mapforge) uses the [Mapforge icon](https://github.com/mapforge-org/mapforge/tree/v2026.12/public/logo/pwa) and [original wide screenshots 1–3](https://github.com/mapforge-org/mapforge/tree/v2026.12/public/images/screenshots) of Brijuni, Friedberger Klettersteig and FOSDEM. See the [project credits](https://github.com/mapforge-org/mapforge/blob/v2026.12/docs/credits.md).

[Upstream self-hosting guide](https://github.com/mapforge-org/mapforge/blob/v2026.12/SELF-HOSTING.md) · [Report a package issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
