# Tagr on Umbrel

A music tag editor with a built-in audio player

## First scan

1. In Umbrel Files, copy an MP3, FLAC or other supported audio file to **Downloads → Tagr**. To work on an existing collection instead, choose its folder under **Tagr → Settings → Folder access → Music library** in Umbrel. Back up the originals first. Tagr edits files in place and can move songs to the trash.
2. Open Tagr from the dashboard, usually at `https://umbrel.local:5100`. Trust the Umbrel certificate on your device. Sign in as `admin` with the password shown under **Default credentials** in Umbrel.
3. Choose **Scan library**. The welcome page stays open until the scan finds at least one readable song. Once you see your tracks, open **Library** to upload more files or drop songs onto a folder.
4. Select a track to play it or change its tags. Review the history to undo individual edits. To take several tracks with you, select them and download the ZIP.

## Music and access

The selected folder appears as `/music/Library`. Only this folder and its subfolders are mounted as music. Uploads go into the selected folder. Switching folders leaves your files in place. Run a full scan after switching so the index matches the new selection. Keep the folder writable by UID and GID 1000 for edits, uploads and trash. Avoid scanning while a network share is offline.

Tagr uses its own login so listeners can sign in without your Umbrel password. Under **Settings → Users**, choose **Listener** for playback and downloads or **Tagger** for editing, uploads and trash. Keep the administrator password private. Anyone who can reach the app and has a valid song link can play that song until the link expires.

## Storage and backups

- Back up the music folder separately, including any external storage. The trash lives in `__tagr_trash__` under that folder and expires after 30 days by default.
- Keep the SQLite database on local storage. For a manual backup, stop Tagr and copy its entire `data` directory. This holds users, the index, playlists and edit history. Umbrel derives the administrator password and signing secret from the device seed. A different seed requires a new login and re-entering any ListenBrainz token.
- The package uses the upstream AMD64 and ARM64 image, runs as UID 1000 and disables Tagr Insights. MusicBrainz lookups and optional ListenBrainz scrobbling contact their respective services.

[Documentation](https://tagr.xavirincon.com/docs/) · [Source and AGPL-3.0 license](https://github.com/suitux/Tagr/tree/v1.22.0) · [Release notes](https://github.com/suitux/Tagr/releases/tag/v1.22.0) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-tagr) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
