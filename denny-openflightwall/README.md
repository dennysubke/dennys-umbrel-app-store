# OpenFlightWall on Umbrel

Identify a passing aircraft, see its route on a map or turn a spare display into a flight board. This package runs [OpenFlightWall 1.3.0](https://github.com/dilshanonline/OpenFlightWall/releases/tag/v1.3.0) by Dilshan Wijesooriya. It uses public flight data, so you can get started without an ADS-B receiver or an API key.

## Find your first flight

1. Install **OpenFlightWall** from Denny’s Umbrel Community Store and open it from Umbrel. On a device named `umbrel`, the address is [https://umbrel.local:5057](https://umbrel.local:5057). Trust the Umbrel certificate on that device for browser location and notifications.
2. Enter a town, airport or coordinates in the location prompt, or allow the browser to share your position. Try a radius of 25 km. Select **Save location** in Settings if you want this browser to remember it.
3. Switch between **Cards**, **Table** and **Map**. Click a flight for details. In Settings you can watch for a callsign, registration, airline or aircraft type.
4. For a dedicated display, open [wall mode](https://umbrel.local:5057/?wall=1) on a signed-in screen. Press Esc to return to the dashboard.

## OpenSky limits

Anonymous requests share a limited allowance. The header shows the available credits and the app flags stale positions. If you see a rate limit, wait for the retry time or use an [OpenSky API client](https://opensky-network.org/my-opensky/account). Enter the **Client ID** and **Client Secret** in the app’s Settings. OpenFlightWall checks them with OpenSky and uses the anonymous allowance first. **Clear** removes the saved credentials.

If no flights appear, check the selected location, radius and active filters. OpenSky coverage varies. Some hosting networks cannot reach OpenSky at all. Routes and landing times are estimates. Use this display for plane spotting only.

## Privacy and backups

- Umbrel login protects the dashboard and API. OpenFlightWall has no separate user accounts. Anyone with access to the app can use the shared quota and change or remove the OpenSky credentials. Keep the app private.
- Credentials saved in Settings are stored as plaintext in `data/config/opensky_creds.json` with file mode `0600`. Keep backups private. Restore the app data directory with the app stopped. Display preferences and any saved location stay in each browser.
- Your browser sends the selected coordinates to your Umbrel. OpenSky receives the surrounding search area, and hexdb.io and adsbdb.com receive aircraft identifiers or callsigns. The browser requests tiles from OpenStreetMap, Leaflet from unpkg, images from Kiwi.com and airport-data.com, and typed searches from Open-Meteo. See [upstream privacy details](https://github.com/dilshanonline/OpenFlightWall#privacy).

## Package details

The upstream Docker image is pinned to its Linux AMD64 and ARM64 index. The app runs as UID/GID 1000 with a read-only root filesystem, a temporary working directory and one writable data mount. Only the authenticated Umbrel proxy connects to the web service on its dedicated network. No container port is published directly. The image uses one Gunicorn worker to share its caches and credit counters. The built-in GitHub update check is disabled. Install updates through Umbrel.

[Source and Apache 2.0 license](https://github.com/dilshanonline/OpenFlightWall/tree/v1.3.0) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
