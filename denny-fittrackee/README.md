# FitTrackee on Umbrel

A training log for outdoor workouts, routes and personal records

## First sign-in

1. Trust the Umbrel HTTPS certificate on each device. Open FitTrackee from the Umbrel home screen and keep **Require Umbrel login** enabled. FitTrackee needs HTTPS for its secure session cookies.
2. Enter **owner@fittrackee.invalid** in the email field and use the initial password shown by Umbrel. This placeholder address belongs to the local owner account.
3. Review the privacy policy from the dashboard. Open **Profile → Account** and edit the account. Enter your own email, the current password and a new password. Save the new login in a password manager. The initial credentials displayed in Umbrel do not change when you edit the account. Email delivery and password resets by email are disabled.
4. Under **Preferences**, choose your time zone, language and units. The initial owner uses Europe/Berlin and English. Workouts and maps start private. Review visibility before sharing routes, photos or links.

The package creates one owner on an empty database. The user limit starts at one, so registration is closed. To add people, raise the limit in **Administration**, have them register and activate their accounts there. A limit of zero opens unlimited registration. Keep the Umbrel login in mind when planning access. Third-party clients, feeds and shared links may require an Umbrel session in addition to FitTrackee authentication.

## Record a workout

Choose **Add a workout** and upload an activity from a phone or watch. FitTrackee reads GPX, FIT, TCX, KML and KMZ files. You can also log a session by entering the sport, date, duration and distance. Select a workout to see its route and elevation. Use **Statistics** to compare months and **Map** to switch on the heatmap.

The starting limits are 20 MiB per workout file and 100 MiB per ZIP, with up to 100 files per archive. Imports above ten files run in the background. Adjust the limits in Administration. Large imports and heatmaps use additional storage. In Umbrel app settings, **JWT_SESSION_DURATION** controls the session lifetime in minutes.

## Data and backups

For a personal export, edit your account under **Profile → Account** and select **Request data export**. Download the ZIP when it is ready. Protect it like the original tracks, which can reveal home addresses and routines.

For recovery of the whole installation, use Umbrel backups. Stop the app before a manual filesystem copy. Keep the database, uploads and queue together and protect the Umbrel recovery information used to derive credentials. A personal export covers one account. It cannot restore the database and settings for everyone.

| Directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 18 with PostGIS 3.7, including accounts, activities and heatmap cells |
| `data/uploads` | Tracks, previews, attachments, avatars and account exports |
| `data/redis` | Persistent queue for imports and exports |
| `data/tiles` | Regenerable map tiles, excluded from Umbrel backups |

## Connections

Only the Umbrel proxy joins the shared network. The web service listens on port 5000 behind HTTPS on port 28428. PostgreSQL and Redis share a private network with FitTrackee and its background worker. Both databases require separate credentials. All four services run as UID and GID 1000 with read-only root filesystems, dropped capabilities and no privilege escalation.

Map previews need access to the selected tile server during import. The default is OpenStreetMap. Interactive maps also fetch tiles in the browser. The provider can see the requested areas. Place searches send the query to Nominatim. Review the [map provider settings](https://docs.fittrackee.org/en/installation/map_tile_providers.html) before importing sensitive tracks. Weather and external elevation services are unconfigured.

## Source and credits

[FitTrackee 1.4.0](https://github.com/SamR1/FitTrackee/tree/v1.4.0) by SamR1 and contributors · [Documentation](https://docs.fittrackee.org/en/) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The web service and worker use the published FitTrackee image. [First-run setup](first_run.py) uses the upstream account service. The [web adapter](umbrel_web.py) makes a one-line change to the client in memory. In [GET_APPLICATION_PRIVACY_POLICY](https://github.com/SamR1/FitTrackee/blob/v1.4.0/fittrackee_client/src/store/modules/root/actions.ts), it returns early if the initial configuration is already loading. This prevents a second request from cancelling the first on reload. Users still review the policy themselves. **About** links to the source and package. Recheck this workaround with each upstream release.

The [original icon](https://github.com/SamR1/FitTrackee/blob/v1.4.0/fittrackee_client/public/img/icons/android-chrome-512x512.png) and interface are from FitTrackee. See [NOTICE](NOTICE) and [AGPL-3.0-only](LICENSE). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
