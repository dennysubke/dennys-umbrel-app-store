# Dreeve for Umbrel

[Dreeve](https://dreeve.app) turns activity files into a training log. Compare rides and runs, browse your calendar, follow personal records and see how your routes overlap.

## First launch

1. Open Dreeve from Umbrel. The usual address is `https://umbrel.local:28394/`. Trust the Umbrel HTTPS certificate on the device you use.
2. Sign in as `admin` with the password under **Default credentials** in Umbrel. Save your athlete profile. Dreeve uses these details to estimate training load and heart rate zones.
3. Choose **File upload** in the admin panel and add FIT, TCX or GPX files. The background service checks for files every five minutes. Check **File imports** for each result and select **Return to app** to view the dashboard. Duplicate files are skipped.
4. Set `TZ` in Umbrel’s settings for Dreeve to match your local time zone, for example `Europe/Berlin`. The default is UTC. Set this before a large import.

Keep **Require Umbrel login** enabled. Dreeve uses a separate login for administration. Without the Umbrel login, anyone who can reach the dashboard could see your training history, routes and photos. Map tiles may come from an external provider.

## Optional Strava sync

File mode works without a subscription. Dreeve supports one import mode at a time. Back up your data before switching modes.

For Strava sync you need a paid Strava subscription and a [Strava API application](https://www.strava.com/settings/api). Follow the [Strava setup guide](https://docs.dreeve.app/importing/strava-import/) with these changes for Umbrel.

1. Use the full HTTPS address for the website. Use only its hostname for the authorization callback domain. If you use another hostname, set `APP_URL` to that full address in Umbrel. Serve Dreeve at the root of the hostname.
2. Set `IMPORT_MODE` to `stravaApi` and enter `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET` in Umbrel. Leave `STRAVA_REFRESH_TOKEN` unset for now. Save and reopen Dreeve.
3. Authorize Dreeve and copy the refresh token it provides into `STRAVA_REFRESH_TOKEN` in Umbrel. Save again. Keep these values private.
4. Set up imports under **Settings → Scheduled actions** in Dreeve. To trigger the first sync manually, open the Dreeve web container’s terminal in Umbrel and run `bin/console app:import:strava`. Large histories can take several runs.

To return to file uploads, select `files` and clear all three Strava values. This package keeps all paths behind Umbrel login. External connectors and inbound Strava webhooks are not configured.

## Backups and recovery

- Enable local backups under **Settings → Scheduled actions** or run `bin/console app:backup:create` in the web container. Dreeve keeps the seven newest archives by default. Copy important backups to a separate device.
- The web and daemon containers share `data/database/`, `data/files/`, `data/build/` (render cache), `data/watch/` (pending imports) and `data/backups/`. For a full filesystem copy, stop Dreeve first. Back up the entire directory and keep a separate record of your settings.
- To restore a full directory copy, stop Dreeve, preserve the current directory separately and put the saved directory back with its original ownership (UID and GID 1000). Start Dreeve and check the dashboard.
- For a Dreeve archive, follow the [upstream restore procedure](https://docs.dreeve.app/maintenance/backup-and-restore/) with both services stopped. Use the service name `web` in place of `app` in an Umbrel-configured Compose environment. The archive covers the database and stored files. Pending imports and Umbrel settings require a separate copy.

## Package details

The web server and scheduler use the same [upstream image](https://github.com/dreeveapp/dreeve/pkgs/container/dreeve) pinned to the AMD64 and ARM64 index. Both run without root privileges, with a read-only root filesystem and no published container ports. The web service runs migrations before the daemon starts. Umbrel derives a session secret separately from the admin password. At startup the web service creates a bcrypt hash of that password for Dreeve.

[Source code](https://github.com/dreeveapp/dreeve/tree/v5.9.7) and [documentation](https://docs.dreeve.app/) by Robin Ingelbrecht and contributors. See the [upstream license](LICENSE.dreeve). The icon is a 256 px rendering of the [Dreeve square logo](https://github.com/dreeveapp/dreeve/blob/v5.9.7/public/assets/images/logo-square.svg). Screenshots show Dreeve with synthetic GPX activities.
