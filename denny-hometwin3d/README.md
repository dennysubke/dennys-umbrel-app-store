# HomeTwin3D on Umbrel

Turn a floor plan into a Home Assistant dashboard. Tap a light to set its colour, check door and window sensors, or switch from the overhead view to a walk through the rooms.

## Explore the sample home

Open **HomeTwin3D** from Umbrel and choose **Try Simulation**. The simulation runs in the browser with sample devices. On a machine named `umbrel`, the address is [https://umbrel.local:13034](https://umbrel.local:13034). Trust the Umbrel certificate and use a browser with hardware acceleration and WebGL 2. The browser renders the scene, so the Umbrel server needs no GPU.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-hometwin3d) shows simulated controls. The developer's [furnished reference apartment](https://github.com/Raza55/HomeTwin3D/tree/3cd7f92ba317353db56819aa52c7b98999d68c79/docs/images) is a separate example. The package includes a simple model for testing.

## Connect your home

1. Open Home Assistant and create a **long-lived access token** under **Profile → Security**. Use a dedicated account with the access this display needs.
2. In HomeTwin3D, choose **Connect Home Assistant**. Enter the address and port below, paste the token, then select **Test Connection**. You can skip the Home Assistant add-on installation link.
3. Choose the sample model or upload your own `.glb`. Set the location for daylight and weather. Use **Settings** to match objects to your Home Assistant entities.
4. To model your own rooms in Blender, use the [exporter and setup guide](https://github.com/Raza55/HomeTwin3D/blob/3cd7f92ba317353db56819aa52c7b98999d68c79/docs/GETTING_STARTED.md). Stable identifiers let you update furniture without redoing the device assignments.

| Home Assistant installation | Address field | Port | Connection |
| --- | --- | --- | --- |
| [Home Assistant on this Umbrel](https://apps.umbrel.com/app/home-assistant) | `umbrel.local` or your Umbrel hostname | `8123` | The browser opens a secure WebSocket to HomeTwin3D. The proxy connects to Home Assistant over HTTP on this host. |
| Another device with trusted HTTPS | Full address such as `https://ha.example.org` | Actual TLS port, usually `443` | The browser connects directly using WSS. The server must be reachable by the browser. |

A plain hostname or HTTP address always selects this Umbrel's port 8123, even if you enter another host. Use the explicit HTTPS scheme for a remote system. The camera and media image routes only target the local Home Assistant instance. The optional Supervisor calendar API, Immich album bridge and KALO service are disabled in this standalone package.

## Use the same model on several screens

On the browser with your finished model, open **Settings → System → Shared version (LAN)**. Paste the app password displayed by Umbrel into **Write PIN**, save it and select **Publish now**. That browser can now publish edits automatically. A new browser can load the published version with just the Umbrel login. Each browser needs its own Home Assistant connection for live controls. Leave the PIN blank on displays that should only read the shared model.

| Location | Data |
| --- | --- |
| Browser storage | Home Assistant token, saved write PIN, appearance, camera, local model and unpublished changes |
| Umbrel app data under `data/published/shared/` | Published configuration, device assignments, location, model and imported objects |

Export a ZIP backup before changing browser, hostname or port, and before clearing site data. Umbrel backups only cover the published files. Leave the option to include the token off unless you intend to export credentials. Keep backups private. Anyone who can access the app can read the published floor plan and location. Only save the token and PIN on trusted devices. Revoke a lost device's token in Home Assistant.

Weather uses Open-Meteo with the selected coordinates. The holiday calendar can fetch regional school dates from OpenHolidays. The connection wizard can load a badge from Home Assistant.

## Package details

The package selects the upstream [0.5.105](https://github.com/Raza55/HomeTwin3D/tree/3cd7f92ba317353db56819aa52c7b98999d68c79) image for AMD64 or ARM64 by digest. It starts nginx directly as UID 1000. Umbrel handles authentication and HTTPS on the only exposed port. A dedicated Docker network isolates the web service from other apps. Shared writes require the app password and are rate limited. The proxy forwards WebSocket and image requests only to fixed Home Assistant routes.

HomeTwin3D is maintained by Raza55 and is based on 3Dash by Kdcius and contributors. See [LICENSE](LICENSE) and [NOTICE](NOTICE). [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
