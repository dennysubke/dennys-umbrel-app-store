# Aurral on Umbrel

[Aurral 3.4.0](https://github.com/lklynet/aurral/releases/tag/v3.4.0) plays your music in a browser or a Subsonic player. Discover artists, bring in playlists and schedule mixes with Flows. The upstream image runs on AMD64 and ARM64. No companion app is required.

## First listen

1. Install **Aurral** from Denny’s Community App Store. Open it from the Umbrel dashboard and sign in to Umbrel if prompted.
2. Enter a username and a unique password to create the local administrator. Leave automatic sign-in on the local network off. Connecting an aurral.org account is optional.
3. On **Your music**, enter `/music` under **Music you already have** and choose **Read in place**. Leave this field empty if you are starting a new collection.
4. Keep **Library folder** set to `/data`. Complete setup and give Aurral time to index your music. You can also add a read-only folder later under **Settings → Library**.

## Storage

| Umbrel location | Aurral path | Purpose |
| --- | --- | --- |
| Files → Home → Music | `/music` | Read-only access to existing tracks |
| Files → Home → Downloads → Aurral | `/data` | Music Aurral manages, playlists and temporary mixes |
| App data → `data/config` | `/config` | SQLite database, accounts, preferences, artwork and jobs |

Change either music folder in the app’s **Folder access** settings in Umbrel. Use separate folders that do not contain one another. Aurral can rename or delete files in its managed library. Changing a folder selection does not move your files. Stop the app before a manual backup and save the complete configuration and music folders separately. Moving the app’s data disk only moves the private app data.

For scheduled mixes, set **TZ** to your time zone in Umbrel, for example `Europe/Berlin`. The default is UTC.

## Listening on another device

Use the app’s HTTPS address, typically `https://umbrel.local:18486`, as the server URL in a Subsonic client. Trust the Umbrel local certificate on the device and use your Aurral account. The player supplies the `/rest/` path. Aurral handles Subsonic authentication directly so players can stream without a browser session. The web interface, setup wizard and web API require Umbrel sign-in.

The app runs as UID and GID 1000 on its own Docker network. Only the Umbrel proxy connects to the web service. Port 3001 stays internal. Music discovery and artwork contact external metadata providers. Playlist imports, download sources and Aurral Connect are optional. Only save music you have permission to download.

[Setup guide](https://docs.aurral.org/getting-started/first-run/) · [Upstream source and MIT license](https://github.com/lklynet/aurral/tree/v3.4.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
