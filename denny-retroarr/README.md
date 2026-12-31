# RetroArr on Umbrel

A game library organizer for PC and retro consoles

## First connection

Open the web container terminal on your own trusted device. Run `cat /app/config/apikey.json` privately and copy the value of `Key` without quotes into the key prompt. Save, then reload. Treat it as an administrator credential. Never send it in chat or attach it to a support request. Use a private browser profile and clear site data before sharing a device.

## Library

Place copies of your own games in `Downloads/RetroArr` in Files. Choose `/media` in Media settings. The mount is read-only to protect originals. Use the library, collections and statistics views. Do not enable file moves, renaming or deletion. Download automation, host game launch, USB tools and device pairing are outside this package. No games, BIOS files or third-party credentials are included.

IGDB metadata needs your own Twitch client ID and secret. Other metadata and artwork providers may also contact third parties. Optional browser playback depends on external emulator components and is not part of the tested library workflow. The Umbrel login protects all routes, including API access.

## Backups

Stop RetroArr before backing up all private app data. Keep config (database, API key and encryption keys) and savestates together, encrypted. Restore on the same version as UID and GID 1000. Back up your game files separately.
