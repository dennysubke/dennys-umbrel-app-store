# Tunarr on Umbrel

[A live TV channel builder for your media library](https://github.com/chrisbenincasa/tunarr)

## Schedule your first channel

1. Open **Tunarr** from Umbrel, usually at `https://umbrel.local:8009`. Sign in to Umbrel and trust the local HTTPS certificate. No separate Tunarr account is required.
2. Copy a few videos to **Downloads/Tunarr** in Umbrel Files. To use an existing collection, select it under **Folder access** in the app settings. Tunarr sees that folder and its subfolders at `/media` with read-only access.
3. In **Settings → Sources**, add a local source, choose **Other Videos** for loose clips and enter `/media`. Wait for the scan. Use a separate source for each organized movie or series subfolder. You can also connect Plex, Jellyfin or Emby at an address the container can reach, such as a LAN IP. A media server is optional.
4. Choose **Channels → New Channel**, give it a name and a number, then save. Under **Programming → Add → Media**, select some titles, review the selection and save the lineup. Open **Guide** to watch. **Auto Create** offers templates.
5. For scheduled jobs, check the time zone in Umbrel settings. Set `TZ` to an IANA zone such as `Europe/Berlin` if needed.

## Watch on another device

Open **[Private player links](https://umbrel.local:8009/player-links)** in your signed-in browser. If your Umbrel uses another hostname, use the same path on that host. Copy the M3U address to an IPTV player on your network. The playlist includes the XMLTV guide URL. Copy the guide separately if the player asks. The receiving device must resolve the hostname and trust the Umbrel LAN certificate. Use the web player if your TV cannot install that certificate.

Both links grant access to the channel streams and guide. Keep them out of public playlists, logs and support requests. To invalidate them, change **PLAYER_LINK_VERSION** in the Umbrel app settings to a value you have never used, save and copy the new links. Reverting to an earlier value restores the corresponding links.

The private player route serves the playlist, guide, local channel icons and continuous MPEG-TS streams. It does not expose the editor or source settings. The native **Export M3U** button, original API paths, HDHomeRun endpoints and web player require an Umbrel session. There is no multicast discovery or extra LAN port. Use the private links for standalone clients.

## Storage and performance

- The upstream image runs as UID and GID 1000. Umbrel selects the pinned AMD64 or ARM64 image. FFmpeg uses software transcoding without direct GPU access. Try a 720p profile and one viewer first on small systems.
- The first installation downloads the image and builds an index. Search indexing is limited to two threads and a 512 MB indexing budget. This is separate from the memory used for playback.
- Back up the app before upgrading. The database, schedules, source credentials, artwork and settings live together under `data/config`. Stop Tunarr before making a manual copy. Keep backups private and back up your original media separately. After switching media folders, rescan the source.
- Only use media you have permission to stream. No channels, TV subscriptions or media files are included.

[Local media](https://tunarr.com/configure/media_sources/local/) · [Channels](https://tunarr.com/configure/channels/) · [Release 2026.12.0](https://github.com/chrisbenincasa/tunarr/releases/tag/v2026.12.0) · [Upstream license](https://github.com/chrisbenincasa/tunarr/blob/v2026.12.0/LICENSE) · [Umbrel tests](https://github.com/dennysubke/dennys-umbrel-app-store/actions/workflows/tunarr.yml)
