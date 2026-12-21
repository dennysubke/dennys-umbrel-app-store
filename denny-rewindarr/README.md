# Rewindarr for Umbrel

[Rewindarr](https://rewindarr.eu/) creates a personal recap and a dashboard from your server’s play history. It reads statistics that Tautulli or Tracearr has already collected. It needs no access to the actual movies or music.

| Media server | What to have ready |
| --- | --- |
| Plex | Tautulli or Tracearr with the server connected, its address and API key |
| Jellyfin | Tracearr with the server connected, its address and API key, plus the Jellyfin URL for sign-in |

## First launch

1. Start the media server and statistics service first. For apps on this Umbrel, choose the local connection below. For other servers, leave **LOCAL_MEDIA** set to **Off**.
2. Open Rewindarr from Umbrel over HTTPS. The usual address is `https://umbrel.local:28383/`. Trust the Umbrel certificate and keep **Require Umbrel login** enabled. Rewindarr lets the first visitor configure the server.
3. Under **Connection**, choose Tautulli or Tracearr. Enter the base URL and that service’s API key. Use **Test** and then **Continue**. With Tracearr, select the server if prompted. For Jellyfin, enter its server URL when the field appears. If you also use Seerr, add its address and API key for requests.
4. Choose the libraries in **General** and continue through Rewind, Dashboard, Activity and History. Sign in with your media server account. The first import of a large library can take a while. Check progress on the Connection page.

Use an address reachable from the container. A separate browser login in front of an API will prevent a connection. Use a trusted HTTPS endpoint for external servers. `localhost` points back to Rewindarr.

## Apps on this Umbrel

Open Rewindarr’s **Umbrel app settings** and set **LOCAL_MEDIA** to the apps that run here. Save the setting. Use the following internal addresses in Rewindarr only.

| Local app | Setting | Server URL |
| --- | --- | --- |
| [Tautulli](https://github.com/getumbrel/umbrel-apps/tree/master/tautulli) | `Tautulli` | `http://local-media:8181` |
| [Tracearr](../denny-tracearr) | `Tracearr` or `Tracearr+Jellyfin` | `http://local-media:3000` |
| [Jellyfin](https://github.com/getumbrel/umbrel-apps/tree/master/jellyfin) | `Jellyfin` or `Tracearr+Jellyfin` | `http://local-media:8096` |

For example, if Tracearr and Jellyfin both run here, select **Tracearr+Jellyfin**. Enter the Tracearr address and its API key, then the Jellyfin address. Set Jellyfin’s public URL to the address viewers open in their browsers. For Plex with Tautulli, a separate Plex address is optional.

These connections use the service names and networks of the linked packages. If you installed Tracearr later, start it first and restart Rewindarr. Before uninstalling Tracearr, switch **LOCAL_MEDIA** to **Off** to release its network. Changing this setting does not erase previously saved API keys. Clear them in Rewindarr or revoke them at the source when you stop using a service.

## Privacy and storage

- Keep the Umbrel login enabled. Viewers need Umbrel access for the app and for shared Rewind links. Review Rewindarr’s own visibility and anonymization settings before sharing.
- The app stores settings, API keys, the generated session secret and cached play history under `data/config`. Protect backups as you would the original data. Restore this directory with the app stopped. Time zone defaults to UTC and can be changed through **TZ**. The browser supplies each viewer’s local time zone for their recap.
- The web service runs as UID 1000 on its own Docker network. An optional helper uses the same pinned image without app storage. When enabled, the start hook joins only that helper to the selected frontend networks. It listens on the Rewindarr side for the selected services and forwards to fixed ports. The service’s own authentication still applies. No raw host ports, Docker socket, media folders or database connections are required.

## Source and credits

The official [5.21.0 image](https://github.com/RaunoT/rewindarr/releases/tag/v5.21.0) is pinned to one multi-platform index for Linux AMD64 and ARM64. Rewindarr is by Rauno Tegelmann and contributors under [GPL v3](LICENSE.rewindarr). The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-rewindarr) uses the [upstream icon](https://github.com/RaunoT/rewindarr/blob/v5.21.0/src/assets/rewindarr.svg) and [three original views](https://github.com/RaunoT/rewindarr/tree/v5.21.0/.github/screenshots).

[Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
