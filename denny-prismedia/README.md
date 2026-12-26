# Prismedia on Umbrel

A private library for movies, music, books and audiobooks

Prismedia combines a media server, a reader and a music player. Browse films by cover, play albums and return to the last chapter of a book. Your library, accounts and playback history stay on your server. Prismedia does not include media.

## First launch

Open the web interface from Umbrel and complete the setup wizard promptly to create your Prismedia administrator account. In **Settings → Watched Libraries**, add a folder and select the scan type that matches the contents. Start with one folder and check the results before indexing a larger collection. Use **Settings → Users** to choose which libraries other accounts can access.

In Umbrel Files, place media in the following folders before scanning. Prismedia has read access to these three folders, including their subfolders. Only put media there that you want the server to be able to read.

| Umbrel Files | Library path in Prismedia | Scan type |
| --- | --- | --- |
| Videos | `/media/videos` | Video |
| Music | `/media/music` | Audio |
| Books | `/media/books` | Books |

For example, copy an album into **Music**, add `/media/music` and enable audio scanning. Audiobooks can be organized in a separate subfolder. No sample titles are installed.

## Storage and privacy

Read-only media mounts allow scanning and playback but prevent renames, moves, deletion and acquisition imports into those locations. Keep original media backed up separately. Before moving an installation, stop the app and back up the entire persistent `data/state` directory (mounted at `/data`), including PostgreSQL and the hidden `.prismedia-secret` file. Restore them together with the app stopped. Without the original secret, encrypted plugin credentials cannot be recovered.

The initial scan, thumbnail generation and video conversion can consume considerable CPU and disk space. Direct playback generally uses fewer resources. Only enable trusted plugins: metadata lookups, downloads and other integrations may send searches or media information to third parties and can require separate accounts or paid services. An interactive Umbrel sign-in can prevent external clients and OPDS readers from connecting directly.

[Prismedia](https://github.com/pauljoda/Prismedia) by Paul Davis is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Noncommercial use only. This community packaging is independent of the upstream project.

## Build and updates

This package runs the [independent community image](https://github.com/dennysubke/prismedia-umbrel) built from [Prismedia 4.0.0](https://github.com/pauljoda/Prismedia/tree/b841cdcccba737cd757002adf88b3952847dc5ab) on native AMD64 and ARM64. The app and its internal PostgreSQL service run as UID/GID 1000 with no extra capabilities. Only the authenticated Umbrel HTTPS proxy is exposed (port 6686). Keep Umbrel login enabled, use a unique Prismedia password and install updates from the Community App Store rather than replacing the container manually. See [NOTICE](NOTICE) for artwork credits.
