# Posterizarr on Umbrel

An artwork generator for media posters, title cards and dynamic overlays

Open Posterizarr through Umbrel on a trusted network. The interface is shared behind Umbrel login. Use the first-run wizard to connect a media server using a reachable URL, not localhost. Add only the providers you need. External providers may receive media titles and identifiers, and some may charge for access.

Use /assets for generated files, /manualassets for custom artwork and /assetsbackup for artwork backups. The package does not mount your media library or Plex data directory. Plex filesystem cleanup is not configured. Start in test mode and review the results before enabling uploads or scheduling runs. Uploads can overwrite existing artwork.

Stop the app before copying data/config, data/assets, data/assetsbackup and data/manualassets. Protect server tokens and API keys in the backup. Restore all four folders with their original ownership.
