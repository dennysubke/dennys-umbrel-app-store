# Airsonic Advanced on Umbrel

A personal music server with playlists and browser playback

## First launch

Open the app via Umbrel over HTTPS. Allow several minutes for Java to initialize. Use the upstream first-run account documented on the login screen and immediately change its password in Settings before sharing access. Keep Umbrel login enabled. External Subsonic clients cannot bypass the Umbrel login. Local audio hardware is not passed through.

## Your library

Upload music you own, then scan the /music folder in Settings. Use the browser player. Podcast feeds contact third-party servers. Only add trusted feeds.

## Storage and backups

The application runs as UID and GID 1000. Private data/music, data/playlists and data/podcasts hold media and exports. The database, accounts and settings live in data/config. Stop the app before copying the entire data directory, protect the backup and restore all folders together with ownership intact. Back up before uninstalling.
