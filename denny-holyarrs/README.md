# HolyArrs on Umbrel

[A media manager for movies, TV shows and music](https://github.com/HolyArrs/HolyArrs)

## First sign-in

Open HolyArrs from your Umbrel dashboard, usually at `https://umbrel.local:6262`. Sign in as **admin** with the password under **Default credentials** in Umbrel. HolyArrs creates the owner before it accepts connections. Change the password in **My account**. Umbrel continues to show the initial password.

1. Connect your media server or choose **Skip for now**. Select the collections you want to manage. Enable **Requests** to let family members ask for titles with their own HolyArrs accounts.
2. On the folders screen, choose one of the prepared paths below for each collection you enabled. You can also pick an existing subfolder.
3. For automatic imports, connect a source and a separate downloader. Run **Test** on each connection. You can finish those steps later in **Settings**.

| Collection | Path in HolyArrs | Default location in Umbrel Files |
| --- | --- | --- |
| Movies | `/downloads/movies` | Downloads → movies |
| TV shows | `/downloads/shows` | Downloads → shows |
| Music | `/downloads/music` | Downloads → music |

## Connect other Umbrel apps

HolyArrs runs independently. For services installed from the official Umbrel store, try the internal addresses below. Use the service's own login or API key. Keep **Reach the local network** enabled for local downloaders. Inside HolyArrs, `localhost` points to HolyArrs itself.

| Service | Address on the Umbrel network |
| --- | --- |
| qBittorrent | `http://qbittorrent_server_1:8080` |
| Transmission | `http://transmission_server_1:9091` |
| SABnzbd | `http://sabnzbd_web_1:8080` |
| Prowlarr | `http://prowlarr_server_1:9696` |
| Jellyfin | `http://jellyfin_server_1:8096` |

Keep incoming files separate from the library directories. For example, have the downloader save into `/downloads/complete` and import movies into `/downloads/movies`. Both apps should see the same files at the same paths. One mount lets HolyArrs use hardlinks when the filesystem supports them.

If you already use Sonarr, Radarr or another manager, see [Import from other apps](https://docs.holyarrs.com/migrate/). Review folder paths and avoid letting two managers rename or remove files in the same library.

## Storage and backups

- **Downloads and media** gives HolyArrs read and write access to the selected folder, initially all of **Files → Downloads**. A short-lived, offline BusyBox container creates the three subfolders as user 1000. Existing files are left in place.
- To use a different disk, pause imports, move the files yourself and choose the new parent under **Folder access** in Umbrel. Update your downloader and media server to match. The path in HolyArrs remains `/downloads`.
- Databases, configuration, backups and the vault key live in the app's private `data` directory at `/config`. Under **Settings → Backups**, save a backup and download the **key kit** separately. Keep the matching key safe so saved passwords can be restored. Back up your media separately.

## Connections and updates

Umbrel handles HTTPS. HolyArrs authenticates members and API clients. Keep password sign-in enabled. The app trusts the Umbrel gateway for forwarded addresses and shares the Umbrel network so it can reach media services. No host port is published by the container.

The default metadata service receives title lookups and provides artwork. Under **Settings → Metadata**, use your own keys or turn lookups off. See the [outgoing connections](https://docs.holyarrs.com/run/outside-hosts/) for details. Public IP and upstream version checks start disabled. Install updates through Umbrel.

The package uses the original [HolyArrs 1.4.1](https://github.com/HolyArrs/HolyArrs/releases/tag/1.4.1) image for AMD64 and ARM64, pinned by digest. [HolyArrs](https://github.com/HolyArrs/HolyArrs/blob/1.4.1/LICENSE) is distributed under AGPL-3.0. The icon and sample views come from the [upstream project](https://holyarrs.com/).
