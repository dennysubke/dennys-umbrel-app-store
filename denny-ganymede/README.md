# Ganymede on Umbrel

[Ganymede](https://github.com/Zibbp/ganymede) records Twitch streams, past broadcasts, clips and chat. You can play the chat alongside a recording, render a separate chat video or open the saved files in another player. Only archive material you have permission to keep.

## First launch

1. Allow **at least 50 GB of free space** on Umbrel. Open Ganymede over HTTPS on port **28412**. Sign in as **admin** with the initial password shown by Umbrel. Keep **Require Umbrel login** enabled. It protects the media files and API as well as the web interface.
2. [Register an application with Twitch](https://dev.twitch.tv/docs/authentication/register-app/). Use a dedicated confidential client. Ganymede uses the client credentials flow. It does not need a public callback to your Umbrel. In the [Developer Console](https://dev.twitch.tv/console/apps), choose **Manage**, copy the Client ID and select **New Secret**.
3. In Umbrel, open **Ganymede → Settings**. Set `TWITCH_CLIENT_ID` and `TWITCH_CLIENT_SECRET` together, then save. Use your Twitch application credentials here. Your Twitch account password is never needed. Anyone with access to Umbrel app settings can see these values. Keep settings, logs and backups private.
4. Reopen Ganymede. Under **Archive**, try one short broadcast. Check the recording and chat before adding automatic rules under **Admin → Watched Channels**. Select the stream types, categories and resolution you want. The local library works without Twitch credentials.

Creating a new secret in Twitch invalidates the previous one. Replace it in Umbrel and save. Leave both Twitch settings blank if you only want to play an existing archive. Set `TZ` to a region and city such as `Europe/Berlin` for local schedules. The default is UTC.

## Storage and backups

| Content | Location |
| --- | --- |
| Video, chat and metadata files | **Files → Downloads → Ganymede** by default, mounted at `/data/videos` |
| Library, accounts, playlists and jobs | PostgreSQL in `data/postgres` |
| Settings and setup state | `data/config`, including hidden files |
| In-progress downloads | `data/temp` |
| Task logs | `data/logs`, excluded from Umbrel app backups |

The archive is separate from the movable app data. To use another drive, choose a dedicated writable folder under **Twitch archive** in Umbrel. When changing folders, finish active jobs, stop the app and copy the whole archive with its directory structure before switching. Keep other files out of this folder. Ganymede can delete recordings under its retention rules.

Back up the archive separately along with the app data. Stop Ganymede before a manual backup and restore the database and configuration together. A directory of recordings alone does not recreate the library. Keep free space on both the archive drive and the app data drive for temporary downloads and conversions.

## How the package runs

The [5.1.1 release](https://github.com/Zibbp/ganymede/releases/tag/v5.1.1) fixes chat conversion. Both Ganymede and PostgreSQL 18.7 use upstream images pinned by digest for Linux AMD64 and ARM64. The app publishes no direct container ports. Its database stays on a dedicated internal network.

Before the web service starts for the first time, an isolated setup container uses Ganymede’s own account API to set and verify the Umbrel password. New registrations start disabled. The initial password displayed by Umbrel stays the same if you later change your password in Ganymede. The setup step preserves that change on restart.

Ganymede runs the API and worker as UID and GID 1000. Each type of queued download, conversion, render and thumbnail task runs one job at a time. Live recordings can run in parallel. Chat rendering uses significant CPU and memory. Leave it off on smaller devices if you only need synchronized chat playback. Allow up to 90 seconds to stop the app.

[Documentation](https://github.com/Zibbp/ganymede/wiki) · [Storage requirements](https://github.com/Zibbp/ganymede/wiki/Storage-Requirements) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Ganymede by Zibbp and contributors is distributed under [GPL v3](LICENSE). The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-ganymede) uses the [original moon icon](https://github.com/Zibbp/ganymede/blob/v5.1.1/.github/ganymede-logo.png), the [playback screenshot and demo](https://github.com/Zibbp/ganymede/tree/v5.1.1#screenshot) with a new backdrop, browser frame and captions. The project demo shows an earlier version of the interface. All featured streams and other artwork belong to their respective owners.
