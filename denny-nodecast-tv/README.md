# NodeCast TV for Umbrel

Watch live TV in your browser, check the program guide and resume movies and series from your home screen. Supply your own authorized IPTV source. No channels, media, guide subscriptions or provider credentials are bundled.

## First launch

1. Open NodeCast TV from Umbrel over HTTPS. On the default hostname, use `https://umbrel.local:28389/`. Trust the local Umbrel certificate on the viewing device.
2. Keep **Require Umbrel login** on. Create a separate NodeCast TV administrator account at the first prompt. There is no preset password. You can enable two-factor authentication and add viewer accounts in NodeCast TV.
3. In **Settings → Sources**, select **Add M3U** for a playlist URL or **Add Xtream** for a server URL, username and password. Give the connection a name and choose **Add Source**. Allow time for the first sync.
4. For a separate program guide, choose **Add EPG** and enter an XMLTV URL. Channel IDs in the guide should match the playlist. Check **TV Guide** and save a channel to your favorites.

## Playback

- Use the LAN address of a local tuner or server that the container can reach. Inside the container, localhost refers to NodeCast TV itself.
- If the browser blocks an HTTP source or your provider rejects cross-origin requests, try **Settings → Transcoding → Network → Force Backend Proxy**. This sends the stream through Umbrel. Your provider still receives requests.
- Some formats require FFmpeg. Under **Settings → Transcoding**, check the detected hardware before selecting an encoder. The GPU permission lets umbrelOS supply compatible hardware when available. Software transcoding also works and can be demanding on small devices. Try a lower resolution if playback stutters.
- Only share access with people you trust. Source URLs may include credentials. Keep your Umbrel password private. The web interface loads HLS.js from jsDelivr and fonts from Google Fonts.

## Data and backups

The service runs as UID and GID 1000 on a separate Docker network. Only Umbrel’s gateway exposes the browser interface. The container has a read-only root filesystem and uses the health check from the upstream image.

`data/nodecast` holds the account and source database, viewing history, favorites, settings, `security.json` and `totp.key`. Keep these files together and protect backups like passwords. Stop the app before a manual restore. Umbrel skips the disposable source cache and `data/transcode-cache` in backups. Longer videos can temporarily use several gigabytes on disk.

## Sources

[NodeCast TV 2.2.8](https://github.com/technomancer702/nodecast-tv/releases/tag/v2.2.8) by technomancer702 and contributors · [GPL-3.0-only](LICENSE.nodecast-tv) · [Source code](https://github.com/technomancer702/nodecast-tv/tree/aa9ca6d3543ac26a0e2cecfae3ac76b92cd2d6e7) · [Container image](https://github.com/technomancer702/nodecast-tv/pkgs/container/nodecast-tv)

The package pins the upstream AMD64 and ARM64 image index. The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-nodecast-tv) uses the upstream [icon](https://github.com/technomancer702/nodecast-tv/blob/v2.2.8/public/favicon.svg) and [screenshots](https://github.com/technomancer702/nodecast-tv/tree/v2.2.8/public/img/screenshots). The media shown illustrates a configured library.

[Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream documentation](https://github.com/technomancer702/nodecast-tv/tree/v2.2.8#readme)
