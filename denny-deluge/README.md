# Deluge on Umbrel

A BitTorrent client with a browser-based download queue

Use the password from Umbrel for the Web UI, then connect to the local daemon. Set a new password in Preferences → Interface if desired. Save files to `/downloads`, mapped only to `Downloads/Deluge`. Back up this folder separately from `data/config`.

The daemon accepts outgoing peer connections without exposing a fixed incoming port. This can reduce connectivity and seeding performance. This app does not include a VPN. Only transfer content you have permission to share.
