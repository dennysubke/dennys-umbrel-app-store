# Calino on Umbrel

A calendar for events and tasks with CalDAV and JMAP sync

## First use

1. Trust the Umbrel HTTPS certificate on your device. Open Calino from the Umbrel home screen and keep **Require Umbrel login** enabled. Calino has no separate password.
2. Choose **Skip for now** to use the local calendar. On a desktop, press **C**, enter an event title, set the time and select **Create**. Open **Today** to see your schedule and tasks.
3. To sync, choose **Connect CalDAV account** on first launch or open **Settings → Sync** later. Enter the HTTPS address of an existing calendar server and your credentials. Use a dedicated app password if your provider offers one.

## Connecting a calendar server

Calino detects CalDAV and JMAP. On servers offering both, choose **Use CalDAV** in the connection settings if you need it. Task and journal support depends on the server. You can also enable contacts under **Settings → General** and sync a compatible address book.

Your **browser** connects to the calendar server directly. Use an HTTPS address that the device can reach and a certificate it trusts. The server must allow CORS requests from the exact Calino origin, for example `https://umbrel.local:28426`. Use the hostname and port shown by your own browser. If a connection fails, open **Settings → Sync**, select the account and run **Diagnose**.

This package supplies the client only. It starts no DAV server or CORS proxy. If you enter a proxy URL, your credentials and calendar requests pass through its operator. Prefer direct access or a proxy you control. The browser can also contact Google Fonts for typefaces and GitHub to check for releases.

## Keeping your data

Events and contacts live in the browser's IndexedDB. Settings and saved account details live in browser storage. Use a separate browser profile for each person. Anyone with access to that profile may be able to read local data. Keep using the same address, port and browser profile to see the same local calendar.

**Umbrel backups do not include browser data.** Before clearing site data, changing the app address or moving devices, sync your changes and use **Settings → Data → Export .ics** for local events. Export contacts separately with **Export .vcf**. Store the files privately. On the new device, sign in to your server again and use **Import Calendar** or **Import Contacts** for local records. Importing events already on the server may create duplicates.

## Package details

The upstream image is pinned to the Linux AMD64 and ARM64 index for 0.45.0. Caddy serves the bundled app on port 8080 inside an isolated Docker network. Only Umbrel's authenticated proxy listens on port 28426 for users. The web service runs as UID and GID 1000 with a read-only root filesystem, temporary Caddy state and no persistent volume. It has no access to the Docker socket or Umbrel files.

The bundled Caddy configuration keeps browser routes such as `/today` reloadable. A missing JavaScript file returns HTTP 404 so a tab left open during an update can recover without caching a copy of the page as a script. Shared account provisioning is disabled.

[Release notes](https://github.com/Ivan-Malinovski/calino/releases/tag/v0.45.0) · [Server setup and CORS](https://github.com/Ivan-Malinovski/calino/blob/v0.45.0/docs/CORS_PROXY.md) · [JMAP support](https://github.com/Ivan-Malinovski/calino/blob/v0.45.0/docs/JMAP.md) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Calino and the [original app icon](https://github.com/Ivan-Malinovski/calino/blob/v0.45.0/public/web-app-manifest-512x512.png) are by Ivan Malinovski. See the [MIT license](LICENSE). The gallery uses fictional appointments and tasks.
