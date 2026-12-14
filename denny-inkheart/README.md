# Inkheart on Umbrel

A PDF library with full-text search and a built-in reader

## Add your first PDF

1. In **Umbrel Files → Downloads → Inkheart**, add a PDF. You can also choose an existing folder in **Inkheart → Settings → Folder access → PDF library** on Umbrel. Only share a folder whose contents belong in this library.
2. Open Inkheart from the Umbrel dashboard. Trust the local Umbrel certificate on your device if prompted. Your Umbrel login protects the library and its document links on HTTPS port `8995`.
3. Wait for the next scan or open the sliders menu **View options → Re-index**. Select a cover to read the PDF. Pin a folder for quick access or use a collection to group PDFs across folders.

## Search and reading

Inkheart scans the selected folder and its subfolders at startup and every 60 seconds by default. Change `SCAN_INTERVAL` in Umbrel’s app settings to reduce disk activity on a large library. The first full-text scan can take time. Image-only scans need OCR before you can search inside them. Filename search works without OCR.

Use Umbrel Files to add, move or remove PDFs. Inkheart has read-only access. Moving or renaming a file changes its ID and can break page links and collection entries. Everyone who can open the app shares the same library, pins and collections. Reading positions stay in the current browser.

## Data and backups

Back up the PDF folder separately from the app. Stop Inkheart before a manual backup of its `data` directory. The `config` folder contains pins, collections, settings and the full-text index. The `covers` and `thumbnails` folders contain previews. Treat the index, previews and backups as private copies of document content.

The official multi-architecture image runs as UID 1000 on an internal network. Only Umbrel’s authenticated proxy connects to the reader. Inkheart processes PDFs locally with telemetry disabled. The browser requests interface icons from Iconify and a support badge from Ko-fi. If your device is offline, some toolbar icons may be missing.

[Source and setup guide](https://gitlab.com/Nystik/inkheart) · [Release 1.5.1](https://gitlab.com/Nystik/inkheart/-/releases/1.5.1) · [Docker image](https://hub.docker.com/r/nobbe/inkheart)

Gallery examples use [Visions of the Future](https://www.jpl.nasa.gov/galleries/visions-of-the-future/) posters by NASA/JPL-Caltech. The sample documents are not installed with the app.
