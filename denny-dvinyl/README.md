# DVinyl on Umbrel

[DVinyl](https://kyonew.me/dvinyl) catalogs physical collections. Look up a pressing, keep track of the shelf it sits on and check your wishlist while shopping. The same library can hold books, movies, games, LEGO sets, board games, trading cards and custom item types.

## First launch

1. Open DVinyl on the Umbrel dashboard. The usual local address is https://umbrel.local:3099. Trust the Umbrel HTTPS certificate on each device, especially if you want to scan barcodes with a phone camera.
2. Keep **Require Umbrel login** enabled. The first person to complete setup becomes the DVinyl administrator. Enter a username, email address and a unique password. If you have an existing DVinyl instance export, you can restore it on the setup screen instead.
3. Choose the active types under **Modules** in the collection admin panel. Try Books with Open Library or use the **Plugin editor** to create a type with your own fields. Neither requires provider credentials. Add an item manually or import a CSV.
4. For record searches and price estimates, generate a personal access token in [Discogs developer settings](https://www.discogs.com/settings/developers). Set `DISCOGS_TOKEN` in the Umbrel app settings, save the change and enable Music in DVinyl. Give the app time to restart after saving settings.

## Optional catalog sources

| Collection | Umbrel app settings |
| --- | --- |
| Records, CDs and cassettes | `DISCOGS_TOKEN` |
| Books | Open Library needs no key. Add `HARDCOVER_API_KEY` for Hardcover. |
| Films and TV | `TMDB_API_KEY` |
| Video games | `TWITCH_CLIENT_ID` and `TWITCH_CLIENT_SECRET` for IGDB |
| Retro games | The official image includes ScreenScraper support. A member can set `SCREENSCRAPER_USER` and `SCREENSCRAPER_PASSWORD` for a higher quota. |
| LEGO | `REBRICKABLE_API_KEY` |
| Board games | `BGG_API_KEY` |
| Trading cards | The included sources need no key. |

Use the [provider guide](https://github.com/Kyonew/DVinyl/blob/v4.0.1/docs/api-keys.md) for setup. Searches can send titles, barcodes and other lookup data to external services. Cover images may load from third-party sites. Keep credentials private. People opening a shared collection link must also pass the Umbrel access check.

## Storage and recovery

- `data/sqlite` holds the SQLite database, including accounts, collections and custom type definitions.
- `data/uploads` holds uploaded covers, item images and avatars.
- `data/backups` holds DVinyl's own backup archives. **Instance admin → Backup** lets you run a backup now or enable a daily or weekly schedule. Scheduling starts off. Backup filenames use UTC.

Before updating, download a full ZIP with images and keep a copy away from your Umbrel. A local scheduled backup shares the device with the original collection. Protect exports because they contain account data. For a manual filesystem backup, stop the app first and copy the entire data directory, including SQLite sidecar files. Preserve your Umbrel recovery information and provider credentials separately.

## Packaging

The pinned upstream image runs on AMD64 and ARM64 as UID and GID 1000. Umbrel handles HTTPS and derives separate signing and session secrets. Only the proxy joins Umbrel's default network. The app has no directly published port.

DVinyl writes generated plugin files alongside its built-in plugins. At boot the app copies the required source files into temporary storage, links the bundled dependencies and assets, then restores custom types from SQLite. This keeps the image read-only and lets an update supply a fresh set of built-in plugins.

The store icon uses the [upstream artwork](https://github.com/Kyonew/DVinyl/blob/v4.0.1/public/ressources/logo.png) on a dark background. Gallery views come from the [public demo](https://demo.kyonew.me/). Cover art belongs to the respective rights holders. See [LICENSE](LICENSE).

[DVinyl documentation](https://github.com/Kyonew/DVinyl/wiki) · [Upstream issues](https://github.com/Kyonew/DVinyl/issues) · [Umbrel package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
