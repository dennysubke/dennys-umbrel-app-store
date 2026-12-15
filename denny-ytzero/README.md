# YT Zero on Umbrel

[YT Zero](https://github.com/Pelski/ytzero) collects uploads from the YouTube channels you choose in a chronological inbox. This package runs the [2026.12.7 release](https://github.com/Pelski/ytzero/releases/tag/2026.12.7) on 64-bit Intel, AMD and ARM devices with umbrelOS 2.0 or later. No other Umbrel app is required.

## Getting started

1. Install **YT Zero** from Denny’s Community App Store. Open it from the Umbrel dashboard over HTTPS on port 18283 and sign in to Umbrel if prompted.
2. Select **Add channels** to follow a creator, or **Import from Google Takeout** to bring over subscriptions. The app also accepts OPML and NewPipe subscription files. Public feeds need internet access but no Google account or YouTube Data API key.
3. Save a video for tonight or the weekend, create a playlist and use tags to group channels by topic. Each profile has its own subscriptions and watch history.

The initial inbox is empty. Some videos cannot play in an embedded player. You can open them on YouTube. The [optional companion extension](https://github.com/Pelski/ytzero/wiki/Browser-Extensions) provides additional playback controls.

## Video folders

Use **Folder access** in the Umbrel app settings to choose either folder. They serve different purposes.

| Setting | Access | Use |
| --- | --- | --- |
| Video downloads | Read and write | Defaults to `Downloads/YTZero` in Umbrel Files. YT Zero sees it at `/data/downloads`. |
| Local videos | Read only | Nothing is shared until you select a folder. YT Zero sees it at `/library`. |

For your own MP4, M4V or WebM videos, select **Local videos**, save the setting and open **Subscriptions → Create local channel**. Enter `/library` or a specific subfolder such as `/library/Courses`. Choose **Create and scan**. Scans cover files in the chosen directory. Use **Scan folder** after adding videos.

Downloads are disabled by default. To use them, enable **YT-DLP Integration** under **Settings → Plugins** and set a storage limit. Use a dedicated folder for material you have permission to save. All profiles share downloaded files and retention rules may remove them. Stop active downloads before changing the destination. Existing files stay in the old folder. Move them separately if you want to keep them available at the new location.

## Data and access

The SQLite database, profiles, settings, watch progress, avatars and managed yt-dlp installation live under the app’s persistent `data` folder. You can move app storage in Umbrel. Back up your videos separately from the database. Temporary playback files, generated thumbnail and Deno caches, and logs are excluded from app backups. Treat backups as private, especially if you add credentials or cookies.

Only the Umbrel proxy connects to the web service on its dedicated Docker network. All routes, including API requests and share links, require an Umbrel session. Clients that cannot sign in to Umbrel may not work. The app runs as UID and GID 1000 with a read-only root filesystem. The image includes Bun, FFmpeg, Deno and yt-dlp. YT Zero manages yt-dlp updates separately from the pinned container image. Local discovery is disabled to keep the private HTTP listener out of LAN advertisements.

YT Zero uses public YouTube services for online content. Requests and playback can be limited by YouTube. The [maintainer has stepped back from active development](https://github.com/Pelski/ytzero/issues/240), though occasional fixes still appear. Keep access within Umbrel and review available updates.

[Upstream documentation](https://github.com/Pelski/ytzero/wiki) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
