# Pulsarr on Umbrel

A Plex watchlist manager for Radarr and Sonarr

Create a local administrator account before linking Plex. Check Plex watchlist visibility and request approval settings. Polling works without Plex Pass. An optional paid Plex Pass enables faster updates.

Connect Radarr or Sonarr using API addresses reachable from Pulsarr. Test one routing rule with authorized content before enabling automatic requests. Interactive sign-in pages prevent direct service connections, and incoming webhooks cannot bypass Umbrel authentication.

Stop Pulsarr before backing up data/pulsarr. Keep the database, logs and linked account credentials private. No media or download directories are mounted.
