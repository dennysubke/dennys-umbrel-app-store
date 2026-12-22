# SoulSync on Umbrel

[SoulSync](https://www.ssync.net/) organizes music, films, TV shows, podcasts and audiobooks and plays them in the browser. Follow an artist, sync a playlist or see what you listen to most. You can start with your own files. No media or subscriptions are included.

## First launch

1. Open SoulSync from Umbrel over HTTPS. On the default hostname the address is `https://umbrel.local:28390/`. Trust the local Umbrel certificate on the device. Wait for the library preparation screen to finish.
2. Keep **Require Umbrel login** on. Select **Set up SoulSync → Usernames and passwords**. Choose a name and a separate password for the administrator. There are no preset credentials.
3. Pick the media types you use. Select **No server** to play files directly. If you already use Plex, Jellyfin or Navidrome, you can connect it during setup or later. Keep the default folder paths.
4. Review the suggested download sources. Remove any you do not want SoulSync to contact, including public HiFi servers. Music setup requires at least one source. External services can receive requests for metadata, availability checks, searches and artwork. Some require an account or API key. Only use media you have permission to access.
5. Choose **Open SoulSync**. Select **Open the player** in the sidebar for playback. The player also has a first-run screen to name the server and choose libraries.

## Add music

**Listen in place.** In Umbrel’s app settings choose **Existing music (read-only)** and select your collection. In SoulSync open **Settings → Library → Folders → Additional music libraries**. Add `/existing`, enable **Read-only** for it and scan the library. Umbrel mounts this folder read-only even if the switch is off.

**Organize copies.** In Umbrel Files open **Home → Downloads → SoulSync → Import** and add copies of your tracks. Review them in **Import**. The managed library is **Music**. SoulSync can write tags, rename, move and delete files in its writable folders. Keep other collections separate and backed up.

## Folders and backups

Each writable folder below starts under **Home → Downloads → SoulSync**. Choose other destinations in Umbrel’s **Folder access** settings. Keep the paths on the right in SoulSync. Selecting a different folder does not move existing files.

| Folder in Files | Path in SoulSync |
| --- | --- |
| Incoming | `/app/downloads` |
| Import | `/app/Staging` |
| Music | `/app/Transfer` |
| Playlists | `/app/Playlists` |
| MusicVideos | `/app/MusicVideos` |
| Podcasts | `/app/podcasts` |
| Audiobooks | `/app/audiobooks` |
| Samples | `/app/samples` |
| Movies | `/media/movies` |
| TV | `/media/tv` |
| YouTube | `/media/youtube` |
| Games | `/media/games` |

Stop the app before a manual backup. Keep the private app data together, especially `data/config` and `data/database` with its hidden encryption key, profiles, artwork and playback history. Protect backups like passwords. Umbrel excludes the log directory. Back up your media folders separately. Moving the app’s data disk only moves private app data.

## Optional connections

- **Media servers and download clients.** Use a reachable LAN address and the service’s own credentials. For Soulseek, set up slskd separately and supply its API key. Point both clients at the same dedicated incoming folder. A browser login screen in front of an API can prevent a connection.
- **Spotify and TIDAL.** Use the same HTTPS redirect address in the provider and SoulSync settings when the provider supports it. The paths are `/callback` and `/tidal/callback` on your SoulSync web address. Complete sign-in in a browser already signed in to Umbrel. The separate HTTP callback ports stay private.
- **Pairing.** Browser playback works with SoulSync Connect off. To pair a native player, first enable password login in SoulSync. In Umbrel’s app settings change `SOULSYNC_CONNECT_DISABLE` from `1` to `0` and save. Use **Settings → Devices** in SoulSync to pair. This activates a separate TLS service on TCP 29390 with SoulSync’s own authentication, outside Umbrel login. It contacts SoulSync’s pairing and certificate services. Leave automatic router forwarding off for local use. Return the setting to `1` to disable the listener.
- **Performance.** Set `TZ` in Umbrel for local schedules. Video conversion can be demanding on small systems. On compatible devices use **Player settings → Converting → Test GPU**. The browser and app use software conversion when no supported GPU is available.

## Package

The web process runs as UID and GID 1000 on its own Docker network. Umbrel handles the web login and HTTPS. Only the optional Connect port has a direct Docker mapping. The package pins the [upstream image](https://hub.docker.com/r/boulderbadgedad/soulsync) for Linux AMD64 and ARM64.

[Release 3.7.4](https://github.com/Nezreka/SoulSync/releases/tag/3.7.4) · [Source](https://github.com/Nezreka/SoulSync/tree/5e12af46f6702b626c5a21c7747998b7c69a2f1b) · [MIT license](LICENSE.soulsync) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-soulsync) uses the project’s [original mark](https://github.com/Nezreka/SoulSync/blob/3.7.4/webui/static/soulsync-mark.png), [dashboard and app tour](https://github.com/Nezreka/SoulSync/tree/3.7.4/assets). The screenshots show a populated example library.
