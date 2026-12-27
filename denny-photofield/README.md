# Photofield on Umbrel

A zoomable photo timeline for your existing folders

[Photofield 0.25.2](https://github.com/SmilyOrg/photofield/releases/tag/v0.25.2) runs on AMD64 and ARM64. Find it under **Files & Productivity** in Denny’s Umbrel App Store.

## Connect your photos

1. Put the pictures you want to browse in one folder in Umbrel Files. You can keep your existing subfolders.
2. Install Photofield. In its Umbrel app settings, select that folder under **Photo library** and save. Leave **Require Umbrel login** enabled. Follow Umbrel’s instructions to trust its HTTPS certificate if prompted.
3. Open Photofield from the home screen. **All photos** opens with the newest pictures first. On an empty timeline, click **Rescan photos**. Give the first scan time to read metadata and build thumbnails.
4. After adding, moving or removing files, click **All photos** at the top and select **Rescan**. Return to this combined collection to scan the entire library. First-level folders also appear as separate collections.

The default local address is `https://umbrel.local:18962/collections/all-photos`. An installation without a selected folder has an empty timeline. The gallery shows a populated example.

## Browse and search

Click a picture to zoom in, use the arrow keys to move between photos and press Escape to return. Pinch on a touchscreen or use Ctrl or Command with the mouse wheel to zoom. The gear menu switches between layouts.

| To find | Enter in search |
| --- | --- |
| Favorites marked with the heart | `tag:fav` |
| Photos you tagged as coast | `tag:coast` |
| Filenames containing sunset | `filename:sunset` |
| Photos taken in July 2026 | `created:2026-07` |

Add tags from an open photo’s info panel. Tagging is experimental. This package runs the upstream viewer without the optional Photofield AI service. Semantic search and face detection require that additional service. Video playback depends on your browser’s codec support.

## Access and backups

Photofield has no separate user accounts. Anyone with access to the app can view and download the selected originals and change tags. Umbrel login protects the browser, API and MCP paths, which can prevent direct use by external clients. The web service has a private internal network and no published host port. Reverse geocoding runs locally. Map views can request tiles from OpenStreetMap in your browser and reveal the area you are viewing.

Umbrel mounts your chosen folder read-only at `/app/photos`. Only connect folders you want everyone using this app to see. Photofield keeps a separate index and thumbnails in `data/index`. Tags and favorites live in `photofield.cache.db`. Deleting the cache loses them. Thumbnails or metadata may remain after disconnecting a folder. Protect backups accordingly.

Back up the original photos separately. For a manual backup, stop Photofield and copy the whole `data/index` directory, including SQLite sidecar files. Restore it with the app stopped. Reconnect the same folder and preserve relative filenames. Rescan **All photos** to pick up changes.

[Usage guide](https://photofield.dev/usage) · [Package tests](../.github/tests/photofield) · [Community support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [License](LICENSE) · [Credits](NOTICE)
