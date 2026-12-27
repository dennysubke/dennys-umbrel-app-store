# Pixelfin on Umbrel

A Jellyfin artwork inspector for finding missing and low-resolution images

Use Pixelfin only on a trusted private network. Do not expose it to the internet. Umbrel login protects the interface. Pixelfin has no separate user accounts, so anyone with access can use saved Jellyfin credentials and modify artwork.

In Settings, add your Jellyfin server using a URL reachable from the container, not localhost. Enter a dedicated Jellyfin API key, test the connection and select the user and libraries to scan. Use Image Rules to adjust resolution thresholds. Back up artwork before editing or restoring it. Review matches in a dry run first.

Stop Pixelfin and save data/state and data/output together. Protect the backup as it contains private server settings, credentials and artwork. Restore both directories with their original ownership. Revoke the Jellyfin key when retiring the installation.
