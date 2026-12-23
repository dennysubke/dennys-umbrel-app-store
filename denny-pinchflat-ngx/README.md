# Pinchflat-NGX on Umbrel

[Pinchflat-NGX](https://github.com/TheBadFella/Pinchflat-NGX) can follow YouTube channels and playlists, download individual videos and catalog existing media. It runs alongside [Pinchflat](../denny-pinchflat) with separate settings, files and browser sessions. Installing NGX leaves the original library untouched.

## First launch

1. Open Pinchflat-NGX from the Umbrel dashboard. The usual address is https://umbrel.local:8930. Trust the Umbrel certificate on your device and keep **Require Umbrel login** enabled. There is no second account to create.
2. Select **New Media Profile**. Give the profile a name, choose a preset or adjust the quality, subtitles and file naming options, then select **Save media profile**.
3. Choose **New Source** and paste a YouTube video, channel or playlist URL. Review the download and cutoff settings before saving. A channel can contain years of uploads. Start with one video to check your settings and available storage.
4. Open **Files → Downloads → Pinchflat-NGX** to find the saved files. To import subscriptions, use **Sources → Import Sources** and review your Google Takeout subscriptions CSV. Imported CSV subscriptions start with downloads paused.

Use only media you have permission to save. YouTube access depends on your network, the video and the version of yt-dlp. If a video requires an account, treat the cookies you supply as login credentials. Use the app's settings to manage them. External podcast readers, bookmarklets and API clients also need to pass Umbrel authentication.

## Storage and existing libraries

- **Video archive** in Umbrel app settings maps one dedicated writable folder to `/downloads`. Keep unrelated files out of it. Review retention and publication-date cutoffs before changing profiles. Cleanup rules can affect items already on disk.
- To switch folders, pause downloads, wait for active jobs to finish and copy the archive with its directory structure intact. Choose the new folder in Umbrel, verify playback and resume downloads. Changing the mount does not copy files.
- For existing yt-dlp files, create a media profile, then choose **New Source → Add Archived Channel**. Enter the channel name and ID, select a profile and create the archive. Preview the folder containing videos and matching `.info.json` files, then use **Import Matching Files**. No second download is required.
- To migrate a complete database, follow the [upstream migration guide](https://github.com/TheBadFella/Pinchflat-NGX/wiki/Migrating-from-Pinchflat). Stop both apps and make independent backups first. Use copies of the old configuration and media. Never point both apps at the same writable database or archive.

## Package details

The pre-start hook creates the default download folder as the Umbrel Files user before Docker mounts it. It leaves permissions on existing folders unchanged.

The [2026.12.1 release](https://github.com/TheBadFella/Pinchflat-NGX/releases/tag/2026.12.1) runs on AMD64 and ARM64. SQLite, settings, metadata and the generated session key live under `data/config`. The app uses `data/work` for temporary files. Back up the video directory separately from the configuration. Stop the app before a manual backup. Protect backups that contain cookies or API keys.

Umbrel terminates HTTPS and controls access. A private nginx gateway renames the session cookie because both editions of Pinchflat use the same name on the same host. It passes through LiveView WebSockets and range requests for playback. Neither container publishes ports directly. Both run without root privileges or Linux capabilities and have read-only root filesystems. The main container needs a writable, executable temporary directory for its private yt-dlp runtime.

**TZ** sets the display and logging time zone. **RETENTION_TIMEZONE** controls the daily 01:00 cleanup check. Both default to UTC. The check only expires items that match enabled retention rules.

[Upstream documentation](https://github.com/TheBadFella/Pinchflat-NGX/wiki) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The icon uses the [official monogram](https://github.com/TheBadFella/Pinchflat-NGX/tree/2026.12.1/docs/assets/brand) on a dark background. The gallery frames the project's [interface screenshots](https://github.com/TheBadFella/Pinchflat-NGX/tree/2026.12.1/docs/assets/screenshots). See [LICENSE](LICENSE).
