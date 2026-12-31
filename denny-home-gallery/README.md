# HomeGallery on Umbrel

A local photo gallery with visual search and a timeline

## First scan

Open Umbrel Files and copy photos to `Downloads/HomeGallery`. Use a small test selection first. Open the app through Umbrel over HTTPS. Allow time for polling, analysis and preview generation, then refresh. Select a photo and press **I** for details. Keep originals backed up separately.

## Privacy and resources

Only the dedicated folder is mounted as the image source. The running gallery cannot write to it. A one-time preparation step changes ownership of the folder only if newly created, empty and root-owned. Do not put links or unrelated private documents there. Authentication is provided by Umbrel; the gallery has no separate per-user libraries. No public shares or original downloads are configured. The local analysis service uses the WebAssembly backend. Scans can consume CPU, RAM and disk space. Both services run on an internal network. Remote address lookup is directed to a closed local port and the map page is disabled. Previews and indexes can outlive a removed source.

## Backup and recovery

Stop the app before copying `data/gallery` including its indexes, previews, database and edit events. Preserve the source folder separately. Restore both sets at their original paths with ownership intact while stopped. Start the same version, check a known item and its metadata, then upgrade through Umbrel.
