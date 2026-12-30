# Mylar3 on Umbrel

A comic library manager for tracking series and upcoming issues

## First run

Sign in through Umbrel. In Settings enter a personal Comic Vine API key for series metadata and set the library location to `/comics`. Save before adding series. Use Wanted → Future Auto-Wants to review tracked first issues. Manage → Scan Comic Library works with paths inside the container. StoryArcs manages reading sequences. This is not a reader.

## Storage and access

`data/config` holds the database, logs and keys. `data/comics` maps to `/comics` and `data/downloads` to `/downloads`. These are private app directories, not shared with other apps. For a local import stop Mylar3, copy authorized files into the relevant folder and ensure UID/GID 1000 can write before restarting. Back up all three directories together while stopped, before removing or updating the app.

Keep Umbrel login enabled. Every signed-in user shares this configuration. Keep internal HTTP port 8090 and root path unchanged. Never expose the service directly. Remote searches require personal credentials; only configure authorized sources. External clients need their own connection and an agreed file transfer or path arrangement. No client or indexer is bundled.
