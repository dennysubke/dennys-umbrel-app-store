# Immich Kiosk on Umbrel

[Immich Kiosk 0.48.1](https://github.com/damongolding/immich-kiosk/releases/tag/v0.48.1) turns a screen with a browser into a photo frame. Run it on AMD64 or ARM64 with umbrelOS 2.x and Immich 3.2 or newer. The display uses the photos available to one Immich account.

## Connect your library

1. Install [Immich on Umbrel](https://github.com/getumbrel/umbrel-apps/tree/master/immich) or use your own existing server. Add photos and let Immich finish generating previews.
2. In Immich, open **Account Settings → API Keys**. Create a key just for this display. Select **asset.read**, **asset.view**, **album.read**, **person.read** and **tag.read** to use the slideshow and URL builder. Copy the key while it is visible.
3. In Umbrel, open the menu for **Immich Kiosk → Settings**. Keep `KIOSK_IMMICH_URL` at `http://immich-local:2283` for the official app on the same Umbrel. For another server, enter its trusted HTTPS base address without a trailing `/api`. The server must be reachable from the Umbrel device. Check the address before entering a key.
4. Paste the key into `KIOSK_IMMICH_API_KEY` and save. Wait for the restart, then open Immich Kiosk from Umbrel. The slideshow starts automatically. If your browser asks, trust your own Umbrel local certificate using the instructions in Umbrel.
5. On each display, sign in through Umbrel over HTTPS on port **22832**. Visit the URL builder by adding `/url-builder` to the app address. Choose the sources and layout, then bookmark the generated URL on that device.

## Key permissions

| Feature | Immich permissions |
| --- | --- |
| Basic slideshow with previews | `asset.read`, `asset.view` |
| URL builder, including albums, people and tags | `album.read`, `person.read`, `tag.read` |
| Album statistics | `album.statistics` |
| People statistics and faces | `person.statistics`, `face.read` |
| Memories | `memory.read` |
| Additional metadata and the About page | `user.read`, `server.about` |
| Originals or archived photos, only when needed | `asset.download`, `archive.read` |

Add only the permissions your display needs. The basic slideshow works with just the first row. The URL builder requests all three lists when it opens, so grant the entire second row as well, even if you only want to change the timing. See the [upstream permission guide](https://docs.immichkiosk.app/installation/#api-key-permissions). Leave write permissions off.

## Customize a screen

Change the default duration, layout, clock, date and album IDs in the Umbrel app settings. To get an album ID, open that album in Immich and copy the UUID from the address bar. Separate multiple IDs with commas. With no source filters the slideshow can pick from the whole accessible library. The clock uses the browser's local time.

For a different view on one device, use the [URL builder guide](https://docs.immichkiosk.app/configuration/url-builder/). A link ending in `/?show_time=false&show_date=false` hides the clock and calendar on that display. Advanced defaults live in `data/config/config.yaml`. Keep the initial placeholder in place, apply the [documented configuration options](https://docs.immichkiosk.app/configuration/) and restart the app. Settings provided by Umbrel take precedence.

## Access and storage

Keep **Require Umbrel login** on. Use a separate Immich account with only selected shared albums for a communal screen. Viewers can change URL filters, open the builder and inspect photo details, including locations. Album selection alone cannot restrict access. Never put an API key in a URL.

The two containers use a dedicated Docker network. Kiosk contacts the official Immich app through Umbrel's port 2283 or uses the server address you provide. A private Caddy service serves the setup instructions until a key is set, then forwards the display and URL builder. It blocks the configuration endpoint, webhooks and photo editing routes. No host ports are bound by either container. Umbrel handles HTTPS and login.

The API key is an Umbrel app setting. It is visible to the device administrator and can be present in Docker configuration and backups. The Caddy startup script checks only whether it is present and removes it from the server process environment. Keep backups private. The package mounts the configuration read-only, needs no access to the Immich database or photo directories, and leaves offline downloads disabled.

## Troubleshooting

- **Setup still appears** — Save the key in the settings for Immich Kiosk and reopen the app after the restart. Clearing the key restores the setup page.
- **No pictures** — Check that Immich is running, the key is current and previews are ready. Remove filters and try the root app address. Check the server address and certificate if you use another server.
- **A new screen cannot sign in** — Install the Umbrel local certificate on that device and open the app from the Umbrel dashboard first.
- **Changing servers or removing Kiosk** — Revoke the old key in Immich. Clear the saved key before changing the destination address.

The gallery uses the [upstream app icon and photo views](https://github.com/damongolding/immich-kiosk/tree/v0.48.1/assets) and the [URL builder screenshot](https://github.com/damongolding/immich-kiosk-docs/blob/ee542b8df849c81ab310012bf7e73a392f31f106/src/assets/url-builder.png) from the Kiosk documentation. Weather in the example needs a separate [weather configuration](https://docs.immichkiosk.app/configuration/weather/).

[Upstream documentation](https://docs.immichkiosk.app/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
