# HAD on Umbrel

[Home Assistant Dashboard 0.8.0](https://github.com/SamerBerjawi/HAD-HomeAssistantDashboard/releases/tag/v0.8.0) puts room controls, scenes, camera feeds and energy charts on a tablet or browser. The package uses the upstream release for Linux AMD64 and ARM64.

## First launch

1. Open HAD from Umbrel over HTTPS. To look around without connecting any devices, select **Explore Demo Dashboard**. Demo changes stay in that browser. Select **Connect Home Assistant** to switch to live data.
2. Finish setting up your [Home Assistant](https://apps.umbrel.com/app/home-assistant) account and devices. For the official app on the same Umbrel, leave **HASS_URL** blank. HAD reaches Home Assistant on port 8123. You can also use Home Assistant on another machine.
3. For another server, enter its base URL in **Umbrel → HAD → Settings → HASS_URL**. Use a DNS name or IPv4 address with the scheme and any required port. Examples include `https://ha.example.org` or `http://192.168.1.40:8123` on a trusted LAN. Omit credentials, paths and query strings. The containers must be able to resolve the address. Use a LAN IP for a device advertised only via mDNS. HTTPS requires a trusted certificate.
4. Save the settings, reopen HAD and keep the prefilled **Home Assistant URL** ending in `/api/ha`. It connects your browser through Umbrel to the configured instance.
5. Choose **Sign In with Home Assistant** if your browser can reach the Home Assistant sign-in page. Alternatively, open **Profile → Security → Long-Lived Access Tokens → Create Token** in Home Assistant. Create one token per display, select **Long-Lived Token (LLAT)** in HAD and click **Connect with token**. Keep the token out of app settings, URLs and logs.

Use a separate Home Assistant account with the permissions needed on that screen. The browser remembers its session. Sign out on all displays before changing servers. Revoke a lost display’s token in Home Assistant. Changing servers keeps the existing HAD layout and history.

## Access and storage

| Component | Location | Purpose |
| --- | --- | --- |
| Dashboard | HTTPS port 13037 | Umbrel login, then Home Assistant authentication for live data |
| Layouts and snapshots | `data/config` | Shared configuration, including any saved camera URLs |
| Uploaded files | `data/assets` | Vehicle artwork and other custom images |
| Energy history | `data/energy` | Local SQLite database |
| WebRTC | TCP and UDP port 18556 | Optional camera media on the LAN |

The browser uses HTTPS and secure WebSockets to Umbrel. The gateway forwards a limited set of calls to the selected Home Assistant server. It drops cookies and forwarded client headers. HAD validates tokens directly against the same server. No Home Assistant proxy or CORS changes are required for the default setup. The connection from Umbrel to an HTTP server is unencrypted. Use HTTPS for an external server. For OAuth, the browser opens the selected server’s own sign-in page.

Back up the entire app data directory together. Stop HAD before manually copying it. Keep backups private and encrypted, especially if camera links contain credentials. Home Assistant needs its own backup.

## Cameras

Use a Home Assistant administrator account to add an RTSP source under **Settings → Cameras & RTSP Feeds**. Choose **Auto** for WebRTC with HLS fallback, or **HLS** when the media port is unreachable. The go2rtc API stays on a separate container network. The RTSP listener is disabled. Stream registrations are temporary and HAD restores them from its configuration on startup. Keep the media port on your local network.

The upstream WebRTC client may contact Google STUN servers. Demo artwork loads from Unsplash. Availability of live views depends on the entities, integrations and data in Home Assistant.

## Credits

HAD, its icon and the demo interface are by [Samer Berjawi](https://github.com/SamerBerjawi/HAD-HomeAssistantDashboard) under the [MIT license](LICENSE). Camera support uses [go2rtc 1.11.0](https://github.com/AlexxIT/go2rtc/releases/tag/v1.11.0). Report packaging issues in the [Community Store](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
