# Karaoke Eternal on Umbrel

A karaoke party where guests queue songs from their phones

## Set up your party

1. Put your own karaoke tracks in the **Music** folder on Umbrel. Only use material you have the right to play. No music is included.
2. Install the app and leave **Require Umbrel login** on. Trust the Umbrel HTTPS certificate and open [Karaoke Eternal](https://umbrel.local:6968/) from Umbrel. Substitute your own hostname as needed.
3. Create the first administrator account with a unique password. There are no preset credentials. In **Account → Preferences → Media Folders**, add `/mnt/karaoke` and wait for the scan.
4. In **Account → Rooms**, create a room and review its access settings. On the computer connected to your speakers, select **Launch Player**. Allow fullscreen playback. Use a phone to join the room and queue a track.

## Access and storage

The proxy handles HTTPS and WebSockets. A room link cannot bypass Umbrel login. Use trusted devices and never give out your Umbrel password. Playback takes place in the browser, not through an audio device attached to the server. Optional external providers are not configured.

The app sees all of Umbrel Music read-only. Move unrelated private recordings elsewhere before installation. Stop the app before copying `data/database` from its app data folder. Restore that directory to recover the database under `/config`, including accounts and rooms. Back up Music separately before uninstalling.

See the [server guide](https://www.karaoke-eternal.com/docs/karaoke-eternal-server/) and [release notes](https://github.com/bhj/KaraokeEternal/releases/tag/v2.1.0).
