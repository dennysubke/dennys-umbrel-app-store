# Kapowarr on Umbrel

[Kapowarr 1.3.2](https://github.com/Casvt/Kapowarr/releases/tag/V1.3.2) organizes comic books by volume and issue. Use the poster view to spot gaps, check the files assigned to an issue and preview renames. To read your comics, point a reader such as Komga at the same library.

## First launch

1. Open **Kapowarr** from your Umbrel dashboard over HTTPS on port `13039`. Keep **Require Umbrel login** enabled. There is no separate password by default. Everyone with access to the app can manage the same files, settings and provider credentials.
2. Sign in to [ComicVine](https://comicvine.gamespot.com/api/) to get a free API key. In **Settings → General → External Websites**, enter it in **Comic Vine API Key** and click **Save**. Use this field for the provider key. The API key under Security belongs to Kapowarr itself.
3. In **Umbrel Files → Downloads → Kapowarr → Comics**, copy in a few comics you own. Start with a backup. **Volumes → Library Import** looks for matching series on ComicVine. Review each match before importing. **Import and Rename** also changes the folder layout and filenames.
4. To follow another series, use **Volumes → Add Volume**. Choose `/comics` and review the monitoring and download options. Adjust the scan and backup intervals in **System → Tasks**. The initial time zone is UTC.

## Folders and backups

| Inside Kapowarr | Default location | Purpose |
| --- | --- | --- |
| `/comics` | Umbrel Files → Downloads → Kapowarr → Comics | Writable library shared with your reader |
| `/app/db` | Private app storage under `data/db` | Database, settings, credentials and scheduled database copies |
| `/app/temp_downloads` | Private app storage under `data/temp_downloads` | Incomplete downloads |
| `/app/logs` | Memory | Temporary diagnostic logs |

The first start registers `/comics` using Kapowarr’s own setup functions. Later starts preserve your database and folder choices. If you remove the mapping yourself, add `/comics` again under **Settings → Media Management → Root Folders**. Keep the download folder separate, since Kapowarr can empty it.

Choose a different **Comics** folder or time zone in Umbrel’s settings for this app. Changing the folder only changes the mount. Copy your collection first and keep the layout intact. Give Kapowarr a dedicated folder where it can write, rename and delete files. Leave its internal port at `5656` and its Base URL blank.

Back up your comics separately from the database. **System → Backups** can restore the catalog and settings. For a full manual backup, stop Kapowarr and copy both its private data and your library to another disk. Protect these copies and any diagnostic logs. The database can contain API keys and provider credentials.

## Connectivity and platform support

- Searches and metadata lookups go to external services. Review **Settings → Indexers** and the monitoring options before adding a library. Only use sources and content you have permission to access. No accounts, comics or third-party keys are bundled.
- The [upstream image](https://hub.docker.com/r/mrcas/kapowarr) is pinned to a multi-platform digest for Linux AMD64 and ARM64. It runs as UID/GID 1000 with a read-only root filesystem and no published container port. Only the authenticated Umbrel proxy joins the app network. Other apps’ Docker hostnames are outside that network.
- On ARM64 the included x86-64 RAR program cannot run. Kapowarr’s converter fallback skips operations that require it, including CBR to CBZ extraction. ZIP to CBZ and library management work on both architectures.
- The Umbrel package serves the Socket.IO client locally and uses system fonts. Each page requests its API key after Umbrel authentication and keeps it in memory. The package filters the two upstream log messages that print settings or regenerated API keys.
- If you enable a separate Kapowarr password, the browser keeps an encrypted session in the current tab for up to 24 hours. This requires HTTPS and site storage. Close the tab and sign out of Umbrel when you finish on a shared device.

## Sources

[Setup guide](https://casvt.github.io/Kapowarr/installation/setup_after_installation/) · [Library import](https://casvt.github.io/Kapowarr/general_info/library_import/) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Kapowarr, its icon and the adapted web template and browser scripts are from [Casvt/Kapowarr V1.3.2](https://github.com/Casvt/Kapowarr/tree/V1.3.2) under the [GNU GPL v3](LICENSE). The browser client matches the upstream [Socket.IO 4.7.5 distribution](https://cdn.socket.io/4.7.5/socket.io.min.js) and its [MIT license](config/socket.LICENSE). Comic covers in the gallery belong to their respective owners.
