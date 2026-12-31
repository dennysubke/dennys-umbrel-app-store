# SongMirror on Umbrel

A playlist transfer and sync tool for music libraries

## First playlist

Use the HTTPS `.local` hostname assigned by Umbrel, not an IP address or an alias. Open the authenticated web app and sign in as `owner` with the app password shown by Umbrel. Under **Accounts**, connect a dedicated account on a reachable music server such as Navidrome. Use trusted HTTPS. Another app’s browser login is not a direct API endpoint. Do not remove authentication. Some providers need separate developer credentials, registered callbacks or subscriptions. No accounts or subscriptions are supplied.

Use **Playlists → Create Playlist** to import a text list with one `Artist - Title` per line. Review matches and choose a new private destination. Check **Import history** and the destination before setting up sync. Export important playlists first. Changes to a remote library are not reversed by restoring local app data. This package was tested with an isolated Navidrome library, not live third-party accounts.

## Storage and recovery

Settings, linked accounts and history are under `data/state`. The app's private `/music` directory maps to `data/media`. No host library is mounted. Credentials and tokens may be present in app data. Keep the app private. Stop it, back up both directories encrypted and preserve ownership 1000:1000. Pause any sync schedules before restoration. Restore the same version and verify account access and playlist destinations before resuming.

The upstream release tag `v0.8.3` resolves to commit `9b4a95abc9ce1df3159457094923abdd38ba475c`. The image uses its matching immutable digest and commit tag.
