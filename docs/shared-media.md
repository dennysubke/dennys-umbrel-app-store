# Shared media in Umbrel Files

Open **Files** on your Umbrel and select your Home folder in the sidebar. After installing or updating a package, use the paths below inside the app. For example, put a book in **Home → Books**, then add `/shared/books` to a BookLore or Kavita library. Both apps can use the same copy.

On umbrelOS 2, open **App settings → Storage → Access to your folders** to choose a different folder, including one on a USB drive. Apply the changes and restart the app when prompted. A folder marked *optional* below becomes available after you connect it there.

| App | Folder in Files → Home | Path and action inside the app |
| --- | --- | --- |
| BitPlay | `Downloads/BitPlay` | Streams write torrent data to `/app/torrent-data`. Files may be incomplete while streaming. |
| Black Candy | `Music`, `Downloads` | Sync the media library. Both appear read-only under the existing `/media_data` root as `Umbrel-Music` and `Umbrel-Downloads`. |
| Swing Music | `Music`, `Downloads` | Add `/shared/music` or a subfolder of `/downloads` to the root directories in Settings. Both are read-only. Keep `/music` selected to include an existing library. |
| BookLore | `Books`, `Downloads` | Add `/shared/books` or a subfolder of `/downloads` as a library path. Both are read-only. The original `/books` path supports uploads and edits. |
| Kavita | `Books`, `Downloads` | Add `/shared/books` or a book or comic folder inside `/downloads` to a library and scan it. The new Books mount is read-only. Existing `/manga`, `/documents` and `/downloads` paths keep their access modes. |
| Emby | `Videos`, `Music`, `Downloads` | In **Dashboard → Library**, add `/shared/videos`, `/shared/music` or a subfolder of `/downloads`. All three are read-only. Existing movie, TV and music paths keep working. |
| Stremio | `Videos`, `Downloads` (both optional) | Select the folders you want to share. Enable **Local Files** in the streaming server settings and restart Stremio. The add-on scans `/root/Videos` and `/root/Downloads` read-only for supported files, including MP4 and MKV. |
| Decypharr | `Downloads/Decypharr` | The qBittorrent **Symlink/Download Folder** is `/downloads`. Existing custom paths are preserved. In symlink mode, playback in another container also requires the link target to be mounted at the same path there. Use Decypharr’s download mode for standalone files. |
| Papra | `Documents/Papra` | Create a folder named after the organization ID from your Papra URL, for example `Documents/Papra/org_…`. Drop a document there. Papra archives it and moves the input into `ingestion-done` under that organization. Failed imports go to `ingestion-error`. |
| Readur | `Documents/Readur`, plus `Downloads` (optional) | In **Sources**, create a **Local Folder** source for `/shared/documents` or a selected subfolder of `/downloads` and sync it. Both sources are read-only. The original watch folder and uploads are separate. |
| BookStack | Browser upload | Attach a PDF to a wiki page, or use **Books → Import** for a BookStack Portable ZIP. BookStack has no directory scanner for PDF or EPUB libraries. |

[Umbrel folder settings](https://umbrel.com/support/apps/app-settings) · [BookStack import formats](https://www.bookstackapp.com/docs/user/export-import/)
