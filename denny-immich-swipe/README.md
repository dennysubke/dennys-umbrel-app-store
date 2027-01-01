# Immich Swipe on Umbrel

A swipe-based photo review tool for Immich

Install and initialize the official Immich app on the same Umbrel. Open Immich Swipe through Umbrel HTTPS. Enter the local URL you use to open Immich and your dedicated API key. The URL identifies the library in browser storage; the built-in proxy always targets the official local Immich service. A remote library is not supported.

For photo review, start with user.read, asset.read, asset.view and album.read. Add asset.update for favorites, albumAsset.create for album assignments or asset.download for original videos. Leave asset.delete off unless you intend to move real photos to the trash. Check Immich trash retention and backups first. Undo is not a backup.

Open Settings to select an album or change review order. Use the right arrow to keep a picture. F marks it as a favorite in Immich. Review history, preferences and the key live in this browser, not in the app backup. Only use a trusted browser. Log out, clear site data and revoke the key in Immich when retiring a device. Back up Immich separately.
