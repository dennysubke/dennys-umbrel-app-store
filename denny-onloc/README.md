# Onloc on Umbrel

Find an Android phone, see its last location and battery level, and retrace a trip on the map. A new server starts empty. The gallery shows fictional devices, locations and connections in the original Onloc web app.

## Connect your first device

1. Open Onloc from Umbrel over HTTPS. Leave **Require Umbrel login** on. Register a new Onloc username and password. The first account becomes administrator and registration closes by default.
2. In **Devices**, choose **+**, enter a name and select **Mobile App** for an Android phone. **Tracker** is for a location source without remote controls. Creating a device alone does not collect locations.
3. Install the [Onloc Android app](https://github.com/onloc-app/onloc-android/releases). Make sure the phone trusts your own Umbrel certificate authority. Open the server address in the phone browser first and verify the certificate. Use your Umbrel HTTPS hostname with port 6144, for example `https://umbrel.local:6144`. Enter just that address in the app, without an API suffix, and sign in with the Onloc account.
4. Select the device, grant the permissions you need, choose an update interval and enable the location service. Confirm the latest time in **Dashboard**. More frequent updates can use more battery. Ring, flash and lock require support and permission on the phone.
5. For use away from home, provide a private connection such as a VPN. The hostname must resolve over that connection and match the certificate. A local `.local` name may only resolve on your LAN. Do not forward the service directly to the public internet.

To share a device, let the other person create an account on your instance, connect in **Connections**, then choose the device and its allowed actions. Registration through the web UI requires an Umbrel session even when Onloc registration is enabled. Keep it closed when finished. Only track devices with the owner's and user's consent.

## Data and access

The Umbrel gateway terminates HTTPS. Caddy routes the UI, API, Socket.IO and avatar images on a single origin. No container publishes a host port. Only the API and PostgreSQL share the private database network.

The web app, registration, API documentation, server settings and admin user list require Umbrel login. The Android routes listed in `docker-compose.yml` use Onloc's own authentication for personal data and commands. The server status and login are reachable before sign-in. Anyone with an avatar image URL can load it. Choose non-sensitive profile images.

Location history, accounts and settings live in `data/db`. Uploaded avatars live in `data/uploads`. Stop Onloc before making a manual copy of both folders. The database password and token signing key come from separate Umbrel secret derivations. Preserve your Umbrel recovery words separately for restoration. Treat backups as sensitive.

The web client fetches map tiles from Onloc, fonts and sprites from Protomaps, and version information from GitHub for administrators. It can send coordinates to Photon at Komoot to look up place names. Optional UnifiedPush notifications use the configured provider.

[Server bundle 1.1.7](https://github.com/onloc-app/onloc/releases/tag/v1.1.7) · [Web UI 1.3.4 and original icon](https://github.com/onloc-app/onloc-ui/tree/v1.3.4) · [API 1.4.1](https://github.com/onloc-app/onloc-api/tree/v1.4.1) · [Android setup](https://onloc.app/docs/android/usage/)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Maps by [Protomaps](https://protomaps.com/) and [MapLibre](https://maplibre.org/).
