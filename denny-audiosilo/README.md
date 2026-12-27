# AudioSilo on Umbrel

An audiobook server with a web player and personal listening progress

Copy your own audiobooks into Downloads/AudioSilo using Umbrel Files or choose a dedicated audiobook folder in Folder access. Only the selected folder is mounted at /library, read-only. Point the setup wizard at /library. For the best results use a folder for each book.

Open /admin and sign in as admin with the app password shown by Umbrel. Keep that password or choose another. The upstream sign-in hint about container logs does not apply here. Visit /web on the same origin for the player. Keep your Umbrel login private. Native apps, public shares and external pairing links cannot bypass Umbrel authentication.

Review the setup choices before enabling community metadata: lookups can send book identifiers to external services. Automatic server update checks are disabled. The database, local configuration and backups are in data/server. Stop the app before copying that folder. Protect the backup and retain the original ownership on restore. Back up your audiobook folder separately.
