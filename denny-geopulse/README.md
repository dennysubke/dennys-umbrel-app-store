# GeoPulse for Umbrel

[GeoPulse 2.6.0](https://github.com/tess1o/geopulse/releases/tag/v2.6.0) by Oleksandr Chalyi turns GPS records into a searchable timeline of journeys, stops and favorite places. Its [Business Source License 1.1](LICENSE.geopulse) allows personal, non-commercial production use as defined in the license.

## First launch

1. Open GeoPulse from Umbrel over HTTPS. On a default installation the address is `https://umbrel.local:53946`. The first launch initializes PostGIS and downloads place data. Give it a few minutes.
2. Keep **Require Umbrel login** enabled. Register with your own email address and a unique password. The first local user becomes the administrator. Review registration under **Administration** and turn it off if no one else needs an account.
3. Before importing a location history, review the map and reverse geocoding settings below. You can import Google Maps Timeline or GPX files without connecting a phone.

## Track a phone

In **Location Sources**, choose **Add New Source**. For [OwnTracks](https://geopulse.cc/docs/user-guide/gps-sources/owntracks), select HTTP mode, create a unique source username and password, and save. In OwnTracks use HTTP mode with authentication and the complete HTTPS URL shown by GeoPulse. On a default installation it is `https://umbrel.local:53946/api/v1/gps/ingest/owntracks`. Use the source credentials. Keep your Umbrel password and GeoPulse account password separate.

The device must trust your Umbrel HTTPS certificate and be able to reach that address. Away from home use a private connection with a reachable hostname covered by the certificate. If a tracking client cannot trust the certificate, file import still works. No MQTT broker or public port forwarding is required.

Only `/api/v1/gps/ingest/*` skips the Umbrel login prompt so [compatible trackers](https://geopulse.cc/docs/user-guide/gps-sources/overview) can submit updates with source credentials. The web UI, registration, account API, sharing pages and other integrations still require an Umbrel session. Public sharing links and clients that need general API access will encounter the Umbrel login.

## Privacy and storage

GeoPulse stores your history in a private PostgreSQL 18 database with PostGIS 3.6. Map services can see the area you view, and reverse geocoding can send coordinates to Nominatim or its fallback Photon. To use your own compatible servers, set both provider URLs in Umbrel's app settings before importing or recording data. Weather and point of interest lookups start disabled. Immich is optional.

Umbrel stores the database, encryption key, import folder and backups under the app's data directory. Back up the entire app and retain your Umbrel recovery details. A database dump alone omits the key used for encrypted settings. Keep backups private. The application uses a limited database role for normal queries and a separate administrative connection for the built-in restore procedure. See the [backup guide](https://geopulse.cc/docs/system-administration/maintenance/backup-restore) before restoring.

## Package details

The web UI and native compatibility backend use the upstream multi-architecture images. The [PostGIS image](https://github.com/imresamu/docker-postgis) runs on AMD64 and ARM64. Only the Umbrel proxy exposes a port. The app icon and gallery use [GeoPulse artwork](https://github.com/tess1o/geopulse/tree/v2.6.0/frontend/public) and [documentation screenshots](https://github.com/tess1o/geopulse/tree/v2.6.0/docs-website/static/img/screenshots/dark), © 2025–2026 Oleksandr Chalyi. Map credits are shown in the screenshots.
