# DroppedNeedle on Umbrel

A music library for discovering albums and sharing requests

Open DroppedNeedle from your Umbrel dashboard and create the administrator account. You choose the username and password. Add other listeners under **Settings → Users**. They can open `/login` at the same HTTPS address and sign in with their own DroppedNeedle accounts.

## Play your music

1. Copy your albums into **Files → Downloads → DroppedNeedle → music**.
2. Open **Settings → Library** in DroppedNeedle, add `/data/music` as a library folder and select **Scan for changes**.
3. Open an album and press **Play**. Scanning reads your files. Library Management lets you preview and apply changes to their tags and locations.

To use another collection, select its parent under **Umbrel app settings → Folder access → Music and completed downloads**. That folder appears at `/data`. Add the corresponding music subfolder in DroppedNeedle. The folder is writable for imports and approved edits.

## Requests and music players

To fulfill music requests, connect your own slskd, SABnzbd, NZBGet or Deemix instance under **Settings → Download Client**. To share completed files, configure the client to save into **Downloads/DroppedNeedle/complete** and select `/data/complete` as the corresponding path in DroppedNeedle. Keep completed downloads separate from the scanned music folder. You can also import music you already own by dropping it into the web interface.

For a phone or desktop player, enable the required API under **Settings → Connect Apps**. Under **Profile → Connect Apps**, create an app password and copy the server URL. OpenSubsonic uses `/subsonic` and Jellyfin-compatible clients use `/jellyfin`. Enter your DroppedNeedle username and the app password in the player. A device using the Umbrel LAN HTTPS address must trust your Umbrel certificate authority.

## Backups

Umbrel app data holds the SQLite database, encryption key, playlists, installed plugins and pending uploads. Keep the database on a local disk. For a manual backup, stop DroppedNeedle, copy its full app data and back up the shared media folder separately. Restore the database and encryption key together.

[Upstream documentation](https://github.com/DroppedNeedle/DroppedNeedle/tree/v3.4.0/docs) · [Release 3.4.0](https://github.com/DroppedNeedle/DroppedNeedle/releases/tag/v3.4.0)
