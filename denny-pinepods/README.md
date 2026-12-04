# PinePods on Umbrel

A podcast player that syncs subscriptions and listening progress

Open PinePods from your dashboard and sign in as **admin** with the password in **PinePods → App settings → Default credentials**. Update the administrator email and password in PinePods. You can create separate accounts for other listeners.

## Start a library

Search for a show or add its RSS feed. Use OPML import to bring over subscriptions from another player. Downloads, playlists, saved episodes and listening progress belong to the signed-in user.

To add your own recordings, create one folder per show under **Files → Downloads → PinePods** and copy your audio files into it. In PinePods, open **Settings → Add Local Podcast**, browse to `library`, and select the show's folder. To use an existing collection, choose it under **Umbrel app settings → Folder access → Local podcast library**. PinePods reads the source files and keeps its generated artwork in app data.

## Connect a phone

Enter the full HTTPS address opened by Umbrel in the PinePods app. For the standard Umbrel hostname this is `https://umbrel.local:8040`. Trust the Umbrel local certificate authority on devices that use this address. For AntennaPod and other gpodder-compatible players, enable the sync server in your PinePods sync settings and create an app password there.

For access through your own domain, forward HTTPS and WebSocket traffic to the Umbrel app gateway and set **PINEPODS_PUBLIC_URL** in advanced app settings to your public HTTPS origin. RSS links and client setup then use that address.

## Backups

Umbrel app data includes PostgreSQL, Valkey, downloaded episodes, generated artwork and PinePods backup files. Back up the source audio folder separately. For a manual filesystem copy, stop the app first and restore all app data together with the original Umbrel recovery material.

[PinePods documentation](https://www.pinepods.online/) · [PinePods 0.9.2](https://github.com/madeofpendletonwool/PinePods/releases/tag/0.9.2)
