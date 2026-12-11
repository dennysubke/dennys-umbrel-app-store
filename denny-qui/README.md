# qui on Umbrel

A single dashboard for your qBittorrent servers

## Connect your first server

1. Open **qui** from the Umbrel dashboard. Sign in as `admin` with the password shown in the app’s **Default credentials**. You can change it in qui after signing in.
2. Open **Settings → Instances → Add Instance**, give the server a name and enter its Web UI address. For the official qBittorrent app on this Umbrel, use `http://qbittorrent_server_1:8080`. For another server, use its LAN address or HTTPS URL reachable from Umbrel.
3. Enter that server’s qBittorrent username and password and save the instance. Repeat for additional servers. Open **Unified** to browse the combined torrent list.

## Work with local downloads

Torrent management, tags, automation rules and metadata snapshots work over the qBittorrent API. For features that open or change files on disk, open qui’s settings in Umbrel, select **Folder access → qBittorrent downloads** and choose the folder qBittorrent mounts at `/downloads`. For the official app with its default settings, select **Home → Downloads**. Then enable **Local Filesystem Access** for that instance in qui. Both apps must see the files at the same container paths. Leave local access off for a remote server whose files are elsewhere.

## Back up qui

The app keeps its settings, SQLite database, encryption secret and metadata snapshots together in `data/config` under its app data root. For a manual copy, stop qui first and copy the whole directory. Back up the downloaded files and qBittorrent’s own app data separately. qui snapshots can restore torrents, categories and tags. qBittorrent keeps the payload files and seeding counters separately.

The app runs the official pinned Linux AMD64 and ARM64 images. Install updates from the Umbrel App Store. [qui documentation](https://getqui.com/docs/) · [Upstream project](https://github.com/autobrr/qui)
