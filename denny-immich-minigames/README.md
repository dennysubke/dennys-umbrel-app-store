# Immich Minigames on Umbrel

Turn your own library into seven memory games with [Immich Minigames 1.2.1](https://github.com/rairodrb/immich-minigames/releases/tag/v1.2.1). Play in a browser on AMD64 or ARM64. The game accounts are separate from your Immich login.

## Connect your photos

1. Install the [official Immich app](https://github.com/getumbrel/umbrel-apps/tree/master/immich) on the same Umbrel. This package targets Immich 3.4 on umbrelOS 2.x and needs access to its local database. A remote Immich URL alone cannot supply game data.
2. Upload some photos taken on different days. Wait for Immich to finish creating previews. Sign in to the Immich account that owns the photos you want to use.
3. In **Account Settings → API Keys**, create a dedicated key. Select exactly the three permissions below. Keys with extra privileges are refused.
4. Install **Immich Minigames**. Open its app settings in Umbrel, paste the key into `IMMICH_API_KEY` and save. Optionally set `TZ` to your time zone, for example `Europe/Berlin`. Reopen the app after the restart.
5. Sign in through Umbrel over HTTPS on port `22831`. Use `admin@example.com` and the password shown under **Default credentials** for this app. This is a local login. No email is sent. Change the password in your profile. The initial password does not overwrite your changes on restart.

| Permission | Purpose |
| --- | --- |
| `user.read` | Identify the owner via the Immich API |
| `asset.view` | Fetch previews of eligible photos |
| `person.read` | Load thumbnails for the people games |

## Pick a game

Start with **Dateguessr** to guess the date of five photos. **Timeline** asks you to put them in chronological order. More variety in the shooting dates makes both games more interesting.

**More or Less** compares album sizes, photo counts and birthdays. **Geoguessr** needs GPS coordinates and downloads map tiles from OpenFreeMap. **Trivium** uses dates, people and locations for timed questions. For **Immichdle** and **Who’s That Person**, wait for face recognition and name several people in Immich. Fill in birthdays for the age questions. Some clues use embeddings from Immich machine learning.

Use the admin panel to invite players, configure daily challenges and change game rules. Every player uses the same photo library and can see personal details such as faces, birthdays and locations. Use a trusted device and invite only people you trust. Keep the Umbrel login enabled. Web push is disabled.

## What the app reads and stores

The game uses the first successfully connected account. New rounds use online, active timeline items belonging to that account, its own albums and visible people with eligible cover photos. A hidden person can still appear in a normal photograph. Games and reports can retain details of earlier rounds. The browser keeps some images in memory while playing. This package disables offline storage of game pages and previews. Sign out and clear site data on a shared device.

The API key governs identity and previews. Metadata comes through a separate SQL connection. The package uses the internal service credentials from the official Umbrel Immich package for a PostgreSQL foreign server with updates and truncation disabled. Those upstream credentials have administrative privileges. Only the local database administrator has a mapping. The game role can select filtered views and write its game schema. It cannot change the linked owner or access the underlying foreign tables. The adapter maps Immich 3.4 person groups and album memberships to the fields the games expect. It creates no tables, roles or grants in Immich and mounts no Immich files.

Accounts, scores, game history, cached similarity vectors and the library association live in this app’s own PostgreSQL directory under `data/postgres`. Back up this app as well as Immich. Protect backups and Umbrel settings as private data. Removing the game does not remove Immich. Uninstalling the game can erase its history.

## Troubleshooting

- If the connection screen remains, check that Immich is running, that the dedicated key has the exact permissions above and that the app settings were saved. Rotate a key by replacing it with one from the same account. Restart the game to clear the short validation cache.
- If a mode has too few photos, try another mode while Immich finishes its background jobs. Locations, named people, dates and populated albums determine which modes are available.
- A future Immich schema change may require an adapter update. Report the Immich and game versions in the [community store issue tracker](https://github.com/dennysubke/dennys-umbrel-app-store/issues). Never post your key, passwords or private library details.

[Game guide](https://github.com/rairodrb/immich-minigames/blob/v1.2.1/docs/GAMES/OVERVIEW.md) · [Upstream MIT license](https://github.com/rairodrb/immich-minigames/blob/v1.2.1/LICENSE)
