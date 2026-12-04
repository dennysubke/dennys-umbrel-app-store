# YarrTube on Umbrel

A personal video library that saves new uploads from YouTube channels

YarrTube follows YouTube channels and public playlists, saves new videos and plays your collection in the browser. The official image includes yt-dlp, FFmpeg and Deno. Your Umbrel account protects access to the app.

## Set up YouTube

1. In [Google Cloud Console](https://console.cloud.google.com/apis/library/youtube.googleapis.com), select or create a project and enable **YouTube Data API v3**.
2. Under **APIs & Services → Credentials**, create an API key. Restrict its API access to **YouTube Data API v3**. The app makes requests from your Umbrel server, so browser referrer restrictions are not suitable.
3. Open **YarrTube → App settings → Environment variables** in Umbrel. Set `YOUTUBE_API_KEY` and save. Umbrel restarts the app with your setting.
4. Open YarrTube from your Umbrel dashboard. Add a YouTube channel or a public playlist, choose the quality and, for channels, a retention limit, and select how often to check for new videos.

The interface opens before a key has been configured, but finding and synchronizing YouTube sources requires a valid key. A YouTube login alone does not provide this API key. YouTube API quotas and source availability apply.

## Find and keep your videos

| Location | Contents |
| --- | --- |
| **Files → Downloads → YarrTube** | Downloaded videos, metadata, thumbnails and subtitles. Available to YarrTube at `/videos`. |
| App data, `data/config` | SQLite database, channels, playlists, categories, playback progress, settings, avatars, logs and yt-dlp cache. Available at `/config`. |

Use **App settings → Folder access → Video library** to select another dedicated folder. Changing this setting does not move existing videos. To move an existing collection, stop YarrTube, copy the complete contents of its old video folder into the new one, then change Folder access and start the app. Keep the directory layout unchanged so saved paths below `/videos` remain valid.

YarrTube manages the contents of its video library. A channel's retention limit can remove older downloads, and playlist synchronization removes videos no longer included in that playlist. Keep a separate copy of videos you want to archive permanently. Use a dedicated folder rather than mixing unrelated files into the library.

## Plex, Jellyfin and optional AI

Give your media server access to the same video folder through its own Folder access settings, then add a TV Shows library. YarrTube writes metadata and subtitle files alongside the videos. See the [upstream media-server guide](https://github.com/sergigp/yarrtube/blob/v1.0.1/doc/PLEX.md) for agent and library settings.

For Plex library scans and watched-state synchronization, set all three optional variables in Umbrel: `YARRTUBE_PLEX_URL`, `YARRTUBE_PLEX_TOKEN` and `YARRTUBE_PLEX_VIDEOS_PATH`. The last value is the path **as Plex sees it**, which can differ from YarrTube's `/videos`.

For summaries and automatic categorization, configure your own Ollama server inside YarrTube or set `YARRTUBE_ANTHROPIC_API_KEY` in Umbrel. Hosted AI requests are billed to that provider account. These features are optional.

## Backups and updates

Back up both app data and your selected video folder. Stop the app before manually copying its SQLite database. Upstream updates can migrate the database; restore the matching pre-update backup when reverting to an older version. The videos remain in Umbrel Files independently of the app's configuration data.

This package pins the official **1.0.1** multi-architecture image by digest. It supports **amd64** and **arm64**. yt-dlp's built-in updater can refresh its download engine independently, as designed by YarrTube. Downloads depend on the source site's availability and access restrictions.

[YarrTube source and MIT license](https://github.com/sergigp/yarrtube/tree/v1.0.1) · [Installation and configuration](https://github.com/sergigp/yarrtube/blob/v1.0.1/doc/INSTALLATION.md) · [Release 1.0.1](https://github.com/sergigp/yarrtube/releases/tag/v1.0.1)
