# Jellyswarrm on Umbrel

A shared media library across multiple Jellyfin servers

## Set up the first viewer

1. Install the Umbrel HTTPS certificate on your device. Keep **Require Umbrel login** enabled. Open Jellyswarrm from the dashboard or go to [the management page](https://umbrel.local:28430/ui). Use your own Umbrel hostname if it differs.
2. Sign in as **admin** with the password shown in the Umbrel app details. This account manages Jellyswarrm. Create a separate viewer to watch media.
3. In **Servers**, add a trusted Jellyfin server. Choose **Proxy** for the first test. Repeat for any additional servers. Higher priorities take precedence for shared settings.
4. In **Users**, uncheck **Enable Federation** and create a viewer with a strong password. Under **Add server mapping**, pick a server and enter the viewer's existing Jellyfin username and password there. Repeat for each server the viewer can access.
5. Choose **Web UI** or open [the player](https://umbrel.local:28430/). In a compatible Jellyfin app enter the same HTTPS address without `/ui`. Sign in with the viewer's Jellyswarrm credentials. Some devices cannot trust a private certificate. Use a browser that trusts your Umbrel in that case.

## Choose a server address

| Source | Address to enter under Servers | Streaming |
| --- | --- | --- |
| Official Jellyfin app on this Umbrel | `http://umbrel-host:8096` | Proxy |
| Another device on a trusted LAN | Its LAN address and Jellyfin port | Proxy |
| Remote Jellyfin server | Its full trusted HTTPS address | Proxy or Redirect |

The local alias points to Docker's host gateway. It is only available to Jellyswarrm. For a different Jellyfin installation use its reachable address. Avoid localhost, which points back to the Jellyswarrm container.

**Proxy** sends playback through your Umbrel. **Redirect** sends the player to the original server. Choose it only if each player can reach and trust that server directly over HTTPS. Jellyfin keeps the media files and handles transcoding. You can use entirely remote libraries without installing Jellyfin on Umbrel or mounting media folders.

## Organize and protect the library

Jellyswarrm automatically groups libraries with matching names and types. Use **Libraries** to build custom virtual libraries. Under **Settings** you can change the advertised **Public Address** if the hostname changes. Use the complete address including HTTPS and the app port.

The management area under `/ui` requires Umbrel login by default. Playback and the Jellyfin API use Jellyswarrm's own authentication so players do not need an Umbrel account. Keep the port on a trusted network. The gateway limits the management cookie to `/ui` and filters cookies before requests reach upstream servers.

**Auto Create Users On Login** starts off. If you enable it, first-time viewer logins can send credentials to all configured Jellyfin servers. Only add servers you trust. Federation is optional. Providing a Jellyfin administrator account allows Jellyswarrm to create or remove users on that server. Review the remote deletion checkbox before deleting any viewer.

## Storage and recovery

Stop Jellyswarrm before taking a manual backup. Save the entire `data` folder, including `jellyswarrm.toml`, `jellyswarrm.db` and any SQLite sidecar files. Protect the backup. It contains the administrator password and the key used to read saved connections. Restore all files from the same backup and retain your Umbrel recovery information. Back up the media separately on the Jellyfin servers.

The package pins the upstream Jellyswarrm 1.0.0 and nginx 1.30.9 images for AMD64 and ARM64. Both run as UID 1000 with read-only root filesystems. Only the Umbrel proxy joins the shared network. The first launch seeds the local address and account policy. Changes saved in Jellyswarrm survive restarts.

[Upstream release](https://github.com/LLukas22/Jellyswarrm/releases/tag/v1.0.0) · [User guide](https://github.com/LLukas22/Jellyswarrm/blob/v1.0.0/docs/ui.md) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
