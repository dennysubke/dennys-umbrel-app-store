# Open DroneLog on Umbrel

[Open DroneLog 4.0.0](https://github.com/arpanghosh8453/open-dronelog/releases/tag/4.0.0) is a flight logbook for drone pilots. Replay a route alongside its telemetry, compare battery capacity over time and record maintenance for each aircraft.

## First flight

1. Launch Open DroneLog from Umbrel over HTTPS on port 28399. Trust the Umbrel certificate on your device. Keep **Require Umbrel login** enabled.
2. Select **Default** and enter the app password from **Default credentials** in Umbrel. Use **Settings → Profile Password** to change it. The original password shown in Umbrel remains the master password for creating and deleting profiles. If you remove the password from Default, the app sets the original one again on startup.
3. Expand **Import**, select **Browse** or drag a log into the window. Supported files include DJI TXT, Litchi CSV, Airdata CSV, Open DroneLog CSV and DroneDeploy LOG or TSV. Use **Manual Entry** for a flight without a log.
4. Choose a flight to follow its route and inspect the graphs. Select **Overview** for flight totals, locations and battery history. You can export tracks as GPX or KML.

## Optional folder import

In Umbrel’s app settings, choose a dedicated **Flight logs** folder. Put the logs for Default directly in this folder. For each additional profile, create a subfolder with the same name as the profile. Return to **Import** and select **Sync** to look for new logs. The folder is read-only. You decide when to sync.

`KEEP_UPLOADED_FILES` controls copies of future browser uploads. Disabling it leaves existing copies and imported flights intact. `SESSION_TTL_HOURS` controls how long a profile stays unlocked. Restarting Open DroneLog ends active sessions.

## Privacy and storage

- Flight records can reveal takeoff locations, equipment serial numbers and routes. Protect each profile with a password and keep backups private.
- Some encrypted DJI records require a key request to DJI. The shared upstream API key has a rate limit. See [DJI key setup](https://github.com/arpanghosh8453/open-dronelog/tree/4.0.0#how-to-obtain-your-own-dji-developer-api-key) to use your own key.
- Map tiles, address searches and weather lookups can reveal locations to external services. Flight Chat is optional. Your selected model provider can receive flight details when you use it. The external MCP endpoint is disabled. Clients that cannot sign in to Umbrel cannot use the private API.
- Stop the app before a manual backup. Copy all of `data/logbook`, including the DuckDB files, profile settings, credentials, key cache and `uploaded` directory. Restore it with UID and GID 1000. Back up the optional source folder separately.

## Package details

The upstream image is pinned to its AMD64 and ARM64 index. The API listens on loopback. Nginx uses the upstream site configuration on port 8080 behind Umbrel. Both processes run as UID and GID 1000 with a read-only root filesystem and no Linux capabilities. The startup script stops the other process if either exits. The only writable persistent mount is `/data/drone-logbook`.

[Open DroneLog, its icon and screenshots](https://github.com/arpanghosh8453/open-dronelog/tree/9aefb4fb7f117309b902b3b608573e230d4ad070) © 2026 Arpan Ghosh and contributors, distributed under [AGPL-3.0-only](LICENSE). The store icon places the upstream symbol on a square background. The gallery frames the flight detail, overview and location screenshots from the release. Map imagery belongs to its respective providers.
