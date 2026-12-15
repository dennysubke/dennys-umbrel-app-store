# Magic Frame on Umbrel

[A home dashboard for photos, calendars and smart devices](https://github.com/jeremiaa/magic-frame)

## Set up the first screen

1. Open **Magic Frame** on your Umbrel, usually at `https://umbrel.local:8841`. Trust the Umbrel LAN certificate on each device.
2. Enter an email address and a new password to create the Magic Frame administrator. There are no preset credentials. Keep this login for editing.
3. Open **Views**, create a view called **Kitchen** and choose the orientation of your screen. Drag a clock, a calendar or a shopping list onto the grid and save.
4. Open the view link on the display in a browser signed in to Umbrel. For example, a view with the ID `kitchen` opens at `/view/kitchen`. Edit the layout on your laptop and save again to update the display.

## Access and integrations

Umbrel protects the editor, setup, display links, live updates and API. A display needs an active Umbrel session but no Magic Frame editor login. If the Umbrel session expires, sign in again. Use only a trusted device with a locked-down browser. Anyone with access to that session may also have access to your Umbrel dashboard and can operate the controls on the screen.

Home Assistant, Immich and WebDAV are optional. Configure the integrations you need in Magic Frame using addresses reachable from its container. Use the server's LAN address instead of localhost. Photo sources, weather providers and online calendar services may require network access or their own credentials.

Umbrel terminates HTTPS. Leave the Caddy domain settings alone. The package omits Caddy and disables the built-in Cloudflare tunnel. A Magic Frame API token alone cannot sign in to Umbrel, so standalone companion and MCP clients that cannot supply an Umbrel session will not work through this proxy.

## Backups and updates

Install updates through the community store. The app uses the upstream startup sequence, including its database version check. Back up the entire app with Umbrel before updating. For a manual backup, stop the app and preserve `data/postgres`, `data/configs` and `data/wallpapers` together with their ownership and permissions. PostgreSQL holds the accounts, views and integration settings. The wallpaper directory also contains uploaded images. Protect backups as private data. Restore a matching backup before rolling back to an older schema.

## Project

- [Getting started](https://magicframe.dev/docs/getting-started/)
- [Release 1.5.16](https://github.com/jeremiaa/magic-frame/releases/tag/v1.5.16)
- [Magic Frame and its artwork © 2026 Jeremia Arslan, PolyForm Noncommercial 1.0.0](https://github.com/jeremiaa/magic-frame/blob/v1.5.16/LICENSE.md)
- [Report an Umbrel packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
