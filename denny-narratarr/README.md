# Narratarr on Umbrel

An audiobook library and player with built-in discovery

Open Narratarr from your Umbrel dashboard. Sign in as **admin** with the password under **Narratarr → App settings → Default credentials**. Create a separate account for each listener in **Settings → Users** so everyone keeps their own progress.

## Add your first audiobook

Browse **Discover → LibriVox**, pick a recording and choose **Download**. In **Library**, select the book to open the player. If playback is paused, press **Play** in the player bar. Open **Now Playing** to jump to a chapter, change speed or set the sleep timer.

For an existing collection, place each book in its own folder under **Files → Downloads → audiobooks**. Open **Library → Import books → Your library folder**, scan, and choose **Leave where they are** to index those folders in place. To copy books from a separate location, scan `/downloads` and select **Copy in**.

| Folder in Umbrel Files | Path in Narratarr | Purpose |
| --- | --- | --- |
| `Downloads/audiobooks` | `/audiobooks` | Read and write the organized library. Audiobookshelf uses this folder by default. |
| `Downloads/narratarr-incoming` | `/downloads` | Read source files for manual imports or completed downloads. |

Both folders can be changed under **Narratarr → App settings → Folder access**. If you also use Audiobookshelf, select the same library folder in both apps. You can then connect your server under **Settings → Audiobookshelf** in Narratarr.

## External download clients

For qBittorrent, Transmission or SABnzbd, select the client's completed-download folder in Umbrel's **Import and download folder** setting. In Narratarr's download settings, map the folder path reported by the client to `/downloads`. For example, when a client writes to Umbrel's `Downloads/narratarr-incoming` and reports `/downloads/narratarr-incoming`, map that path to `/downloads`. LibriVox downloads go directly into the audiobook library.

## Backups

Stop Narratarr before making a manual copy. Its app data contains the SQLite catalog, accounts, settings and listening positions. Back up the audiobook library alongside the app data so restored titles can play again. Updates are installed through the Umbrel store.

[Narratarr](https://narratarr.com) · [Upstream documentation](https://github.com/narratarr/narratarr/tree/v0.9.8) · [Release 0.9.8](https://github.com/narratarr/narratarr/releases/tag/v0.9.8)
