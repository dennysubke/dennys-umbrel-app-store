# Cliparr on Umbrel

A browser video editor for local files and media servers

## Start a clip

Open Cliparr using the trusted HTTPS address provided by Umbrel. Choose Open Video and select a local file from your device. Set the range, preview your crop and use Export to save the result locally. No server media mount or provider account is required for local editing. Codec availability and export speed depend on your browser. Save your output before closing the tab.

## Optional connections and backup

Plex and Jellyfin require your own accounts and a reachable server. Direct URL access requires a provider connection. Only connect trusted sources. Provider sign-in and streams may contact outside services. Keep Umbrel login enabled. No provider is configured by the package.

Stop Cliparr before backing up the complete data directory, including SQLite files. Restore with the original permissions and the same Umbrel identity. The application key is derived from Umbrel; a different key may require reconnecting providers. Source files and exported clips remain on your device.
