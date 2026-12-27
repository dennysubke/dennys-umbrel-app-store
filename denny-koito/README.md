# Koito on Umbrel

A listening journal with charts, artist statistics and monthly recaps

Open Koito through Umbrel and sign in as admin using the app password shown in Umbrel. Under Settings, open API Keys and create a separate key for each music player. Keep keys private and revoke unused ones.

For a player that supports a custom ListenBrainz server, use https://umbrel.local:6704/apis/listenbrainz/1 and supply the key as its token. If the player adds /1 itself, omit that suffix. Use the actual Umbrel hostname and trust its certificate on the player. Only the submit-listens and validate-token endpoints accept direct client requests. Both require a Koito token. The web interface remains behind Umbrel login.

The package disables Deezer, MusicBrainz and Cover Art Archive lookups and does not relay plays. Artwork can differ from the gallery examples. Stop Koito before backing up data/config, including the SQLite database, imports and cached images. Protect that backup and restore with the same ownership.
