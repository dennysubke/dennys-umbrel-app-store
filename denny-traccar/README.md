# Traccar on Umbrel

[Traccar 6.18.1](https://github.com/traccar/traccar/releases/tag/v6.18.1) shows current device positions and lets you replay journeys, review stops and set geofence alerts. This community package includes MySQL 8.4 LTS and uses the original multi-platform images on AMD64 and ARM64.

## Connect a phone

1. Open Traccar from the Umbrel dashboard. Trust the Umbrel LAN certificate on your computer. The default address is `https://umbrel.local:7938`.
2. Register the first account. It becomes the administrator. Use a unique password and keep public registration disabled. There are no preset Traccar credentials.
3. Install [Traccar Client](https://www.traccar.org/client/) on the phone and note its device identifier. In the web app, choose **+**, enter a device name and copy the exact identifier into **Identifier**. Save the device.
4. On your trusted Wi-Fi, set the client's server URL to `http://umbrel.local:15055`. Replace the hostname with your Umbrel's LAN IP if the phone cannot resolve it. Allow location access, start the service and wait for a GPS fix. Select the device on the map to check its last update.
5. For use away from home, connect over a private VPN and enter your Umbrel's address reachable through that VPN. Keep these ports off the public internet.

**Privacy.** Only track devices you own or have permission to monitor. Device traffic goes directly to Traccar. The identifier tells Traccar which device reported a position. It does not authenticate the sender. People with access to the listener may read unencrypted traffic or submit false positions if they know the identifier. Limit access to trusted devices and networks.

## Connections

| Purpose | Umbrel port | Transport |
| --- | --- | --- |
| Browser, API and live updates | 7938 | HTTPS with Umbrel login |
| Traccar Client and OsmAnd | 15055 | HTTP over TCP |
| GPS103 | 15001 | TCP and UDP |
| GT06 | 15023 | TCP |
| Teltonika | 15027 | TCP and UDP |

Use the [device list](https://www.traccar.org/devices/) to identify your tracker's protocol. Configure the tracker with the corresponding Umbrel port above. Only these four listeners are enabled on first launch. Traccar persists protocol settings in MySQL. Keep their port numbers aligned with the table. Enabling another protocol in Traccar alone does not publish an additional Docker port.

The web interface, WebSocket and API require an Umbrel session by default. A native management client that cannot log in to Umbrel may be unable to connect. **Traccar Client** sends locations to the separate HTTP listener and needs no Umbrel credentials. Do not send dashboard credentials to that port.

## Storage and maintenance

The private MySQL service stores accounts, devices, positions, geofences and settings in `data/mysql`. Device uploads and images live in `data/media`. Traccar keeps custom branding files in `data/override`. Umbrel derives separate root and application passwords from the installation seed. The tracking server receives only its application password.

Stop Traccar in Umbrel before making a manual file backup. Copy the full data root with permissions intact, keep an encrypted copy off the device and save your Umbrel recovery information. Restore both directories together with matching database credentials. Back up before upgrades and monitor storage as trips accumulate.

The package disables automatic device enrollment, server statistics uploads and reverse geocoding. The browser requests map tiles from the selected provider, which can infer the area on screen. Logs go to the container console at warning level. Avoid sharing logs containing identifiers, addresses or positions.

[Quick start](https://www.traccar.org/quick-start/) · [Protocol documentation](https://www.traccar.org/protocols/) · [Upstream source and Apache 2.0 license](https://github.com/traccar/traccar/tree/v6.18.1) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
