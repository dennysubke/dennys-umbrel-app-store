# OwnFlick on Umbrel

A private feed for your photos, videos and music

Install OwnFlick from Denny’s Community Store and open it from the Umbrel dashboard. Enter the app password shown by Umbrel. OwnFlick uses one shared library and password for its viewers.

## Add your media

- **Start a new library.** Open **Files → Downloads → OwnFlick** and copy in photos, videos or music. OwnFlick saves URL downloads in this folder and can move items here to its trash.
- **Browse an existing collection.** Open OwnFlick’s settings in Umbrel and choose a folder under **Folder access → Existing media library**. OwnFlick can index and play these files with read-only access. Favorites and collections are stored separately.
- **Refresh the index.** In OwnFlick, open **Settings → Rescan Media Library → Scan** after copying files. The app also scans at startup. The first scan of a large library can take a while.

Open **Flow** to swipe through photos and videos, **Library** for the timeline and grid, or **Radio** to play local music. Browsing and playback work on your local network. URL downloads contact the requested provider. Optional AI features require separate configuration.

## Storage

| Location | Contents |
| --- | --- |
| Files → Downloads → OwnFlick | Writable media and URL downloads. Change this location under **Folder access → OwnFlick media**. |
| Folder selected under **Existing media library** | Your original files, mounted read-only. |
| App data → `data/instance` | Index, authentication, favorites, collections, thumbnails and optional `config.yaml`. |

For a manual backup, stop OwnFlick and copy its app data together with the media folders you want to preserve. The app ID is `denny-ownflick` and its web port is `8846`.

[OwnFlick](https://github.com/oddloafhq/ownflick) · [Configuration and Docker guide](https://github.com/oddloafhq/ownflick/blob/v0.8.51/docs/docker.md) · [Release notes](https://github.com/oddloafhq/ownflick/releases/tag/v0.8.51)
