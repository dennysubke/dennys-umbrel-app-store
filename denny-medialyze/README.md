# MediaLyze on Umbrel

A media library analyzer for codecs, quality and storage use

[MediaLyze 0.22.0](https://github.com/frederikemmer/MediaLyze/releases/tag/v0.22.0) is in **Media** in Denny’s Umbrel App Store. It uses FFprobe to inspect your files locally on AMD64 and ARM64. You can scan an ordinary folder without running a media server.

## Scan your first folder

1. Put a few videos in **Files → Downloads → MediaLyze → Input**. To scan an existing collection instead, choose its folder under **Media library** in the Umbrel app settings and save.
2. Keep **Require Umbrel login** enabled. Open MediaLyze from Umbrel and trust the local HTTPS certificate when prompted. The default local address is [https://umbrel.local:18964](https://umbrel.local:18964/).
3. Create the first MediaLyze owner account right away. Save the password. This login is separate from your Umbrel login. There is no email reset.
4. Open **Settings → Libraries → Add library**. Choose a name and a media type. For example, use **Movies** for films and **Shows** for TV episodes. Use separate libraries for music and audiobooks.
5. The folder you picked in Umbrel appears as **Root**. Stay there to scan the entire folder, or open a subfolder. Click **Add current folder** and **Create library**.
6. Click **Manual scan** beside the library. Once the scan finishes, open the library to see the file list and charts. Open **Storage Map** to find large files or **Compare files** to check versions side by side.

Large first scans can take a while. Manual scans pick up changes. For daily scans, first set **TZ** to your time zone in Umbrel’s app settings. The default is UTC. Duplicate detection is optional. Comparing file hashes reads much more data than comparing filenames.

## Folders and conversion

| Umbrel location | MediaLyze path | Use |
| --- | --- | --- |
| Downloads/MediaLyze/Input | `/media` | Read-only originals. You can choose a different **Media library**. |
| Downloads/MediaLyze/Output | `/transcode-output` | Writable copies. You can choose a different **Converted videos** folder. |
| App data in `data/config` | `/config` | Accounts, settings, SQLite index, scan history and working files. |

Keep input and output separate, with neither inside the other. Only give write access to a dedicated output folder. To change the input later, let running jobs finish, change the folder in Umbrel, check the library paths and rescan.

Video conversion is optional. In **Settings → Transcoding**, keep **Central Output Folder** selected. Writing beside the source and replacing originals are unavailable on the read-only library. Umbrel can expose compatible GPUs. If the hardware probe finds no usable encoder, select **CPU only**. Try a short video first and check free space before starting a batch.

## Privacy and backups

MediaLyze runs as UID 1000 with a read-only container filesystem. The Umbrel proxy handles HTTPS and access to all routes. Keep guest access off unless you intend to share metadata. Telemetry and the federation listener are disabled. Configuring an optional media server connection allows MediaLyze to contact that server.

Stop the app before a manual backup. Copy all of `data/config`, including SQLite sidecar files. Protect this backup as it may contain account data and connection credentials. Back up the input and output folders separately. Restore the configuration while stopped, reconnect the folders and run a scan.

[Upstream source](https://github.com/frederikemmer/MediaLyze/tree/52a49cda4e7a4c55884e92582a1e77b429b05848) · [Accounts](https://github.com/frederikemmer/MediaLyze/blob/v0.22.0/docs/user-access.md) · [Transcoding](https://github.com/frederikemmer/MediaLyze/blob/v0.22.0/docs/transcoding.md) · [Tests](../.github/tests/medialyze) · [Support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [License](LICENSE) · [Credits](NOTICE)
