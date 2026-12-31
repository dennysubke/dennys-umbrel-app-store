# Tome on Umbrel

A personal ebook library with a browser reader

## First read

Open Tome through Umbrel, create your local administrator and keep its password separate from your Umbrel password. Use Upload for a DRM-free EPUB. Open the title in Library and select Read. Return to the book page to review your progress.

## Local operation

The server runs on an internal network. Update checks and usage reporting are disabled. The intended workflow uses local uploads and the web reader. Online metadata services, email, cloud accounts and external library imports are not configured. The Umbrel login also covers OPDS, device pairing and sharing routes. Standalone clients cannot use the browser session. Do not expose a second port.

## Backup and recovery

Stop Tome and back up the entire private data folder together: state (database, signing secret and covers), books (managed copies) and bindery (incoming files). Keep backups encrypted and retain original files separately. Restore the complete set with UID and GID 1000 on the same version before starting the app. Do not edit the managed book tree while Tome is running.
