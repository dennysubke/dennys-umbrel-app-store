# YT-DLP Web Player on Umbrel

A browser video player for links supported by yt-dlp

Open the app in Umbrel and paste a trusted video URL. No separate registration is required. Do not upload private cookies or expose this service publicly. Browser extension integration across sites is not part of this package.

The private data/cache folder is reserved for the player. It can contain sensitive metadata and temporary video fragments. The app removes expired content and clears loose files at startup. Never use this directory for archival storage.

At startup, `player.py` adjusts a private copy of the player script so that direct MP4 links without resolution metadata open as video rather than audio. The original image is unchanged.

The package uses CPU processing, limits concurrent processes and disables pip package downloads. Runtime helpers for some providers can still need internet access. Check site permissions before playback.
