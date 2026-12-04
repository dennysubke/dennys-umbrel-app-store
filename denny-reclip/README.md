# ReClip on Umbrel

A downloader for saving video and audio from links

Open ReClip from your Umbrel dashboard. Paste one link or a list of links, choose **MP4** or **MP3**, then choose **Fetch**. Select a resolution when the source offers several. Choose **Download** on a card or **Download All** for a batch. The browser can save the result to your device as well.

## Finding your files

Open **Files → Downloads → ReClip** on Umbrel. Each file has a short job ID and its media title so duplicate titles can coexist. You can rename completed files in Files. The browser’s **Save** button works while its job is active and the file still has its original name.

To use a different destination, open **ReClip → Settings → Folder access** in Umbrel and select a writable folder. Existing files stay in their original location. After restarting the app, use Umbrel Files to reopen completed downloads. Include your chosen folder in your media backups.

## Package version

Upstream publishes source snapshots. Store version `2026.7.10` corresponds to the July 10, 2026 commit `1d161d1`. Umbrel builds the image on first install from a checksum-verified archive. The image includes FFmpeg, yt-dlp, its JavaScript components and Deno. Updates arrive with the store package. Individual sites can limit access by account, region or network.

[ReClip source and MIT license](https://github.com/averygan/reclip/tree/1d161d15a4fe93d9b3371377f0a421dc3e965b10) · [Sites supported by yt-dlp](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)
