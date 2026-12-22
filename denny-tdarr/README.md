# Tdarr on Umbrel

[Tdarr](https://tdarr.io/) checks media files for errors and runs FFmpeg or HandBrake jobs based on rules you set for each library. The official image includes a server and one internal node called **Umbrel**. You can start with the CPU on your existing device.

## First scan

1. Open Tdarr from Umbrel over HTTPS on port **28410**. Trust your Umbrel certificate on this device. Sign in as **admin** with the password in the app’s Umbrel credentials. Keep **Require Umbrel login** enabled. Change the Tdarr password under **Tools → Account**. Umbrel continues to show the initial password.
2. In **Files → Downloads → Tdarr → Media**, place a copy of a short video. Keep an independent backup of the original. Tdarr can overwrite or delete files in a writable library.
3. In **Libraries**, choose **Library +**, give it a name and enter `/media` under **Source**. Set **Transcode Cache** to `/temp`. Leave **Transcodes** off while you review the rules. Select **Options → Scan (Find new)**. Check the codec, resolution and streams under **Search**.
4. To check for damage, leave **Health Checks** on and increase **Health Check CPU** to one on the **Umbrel** node under **Home → Nodes**. For a first conversion, choose a flow or classic plugin stack under **Transcode Options**, enable **Transcodes** and start one **Transcode CPU** worker. Inspect the result before adding more files. Each worker can use several cores.

## Folders and file safety

| Path inside Tdarr | Default location | Purpose |
| --- | --- | --- |
| `/media` | Downloads/Tdarr/Media | Writable working copies. A flow can replace the source. |
| `/output` | Downloads/Tdarr/Output | Writable destination for workflows that save a separate file. |
| `/library` | Optional folder in Umbrel app settings | Read-only access for analysis and health checks. Turn off Transcodes for this library. |
| `/temp` | Private app storage under data/cache | Temporary files only. Allow enough space for every concurrent job. |

The default output folder stays empty until you select it in Tdarr. With a classic stack, enable **Output Folder**, enter `/output` and leave source deletion off. With Flows, review the final steps. Use **Copy to Directory** with `/output` and remove any step that replaces or deletes the original. The basic HEVC template ends with **Replace Original File**.

Keep the source, output and cache separate. Avoid placing the output inside a watched folder. Pause workers and wait for active jobs to finish before changing folders, moving storage or updating the app. In Umbrel app settings you can map the folders to other locations and set **TZ** to your region, for example `Europe/Berlin`. Schedules default to UTC.

## Hardware, access and backups

- The image is pinned to the same multi-platform release for AMD64 and ARM64. Umbrel can pass through a compatible GPU when available. Choose an encoder supported by your hardware and test a short clip before enabling GPU workers. Software encoding can be slow on small boards.
- Only Umbrel’s authenticated proxy exposes the UI. The server and node share a private network. Port 8266 stays internal, so other computers cannot join this installation as remote nodes. No Docker socket or privileged app container is required.
- The image starts its own service manager and runs Tdarr as UID and GID 1000. On first start the server creates an admin account and pairs the local node. A restart preserves the password you set. Tdarr fetches community plugins from GitHub. Review plugins and flows before you run them because they can modify files.
- Keep `data/server` and `data/configs` together for recovery. They contain the database, libraries, plugins, credentials and keys. Stop the app before a manual backup and keep that backup private. Logs and cache are excluded from app backups. Back up your media folders separately.

## Links and credits

[Setup](https://docs.tdarr.io/docs/installation/docker/run-compose/) · [Authentication](https://docs.tdarr.io/docs/other/authentication/) · [Cache behavior](https://docs.tdarr.io/docs/library-setup/transcode-cache/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Tdarr is proprietary software from [HaveAGitGat](https://github.com/HaveAGitGat/Tdarr). Review the [Tdarr EULA](https://github.com/HaveAGitGat/Tdarr/blob/master/LICENSE.md) and plan options before installing. The package pulls the upstream image directly. The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-tdarr) uses the [Tdarr mark](https://github.com/HaveAGitGat/Tdarr/blob/master/assets/tdarr-logo.svg) and screenshots of the application with sample data.
