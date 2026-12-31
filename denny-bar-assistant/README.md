# Bar Assistant on Umbrel

A home bar inventory that matches ingredients to cocktail recipes

## First pour

Sign in through Umbrel over HTTPS, register the first local account, then create a bar. Choose the starter cocktails for a populated library or start empty. Allow time for the initial import and indexing. Registration remains available behind Umbrel login. Use a unique password and keep it safe. Mail delivery, public access and external sign-in are not configured.

## Storage and recovery

Stop the app before copying both `data/bar` (SQLite and uploads) and `data/search` (Meilisearch index). Restore both together with the app stopped on the same Umbrel with its original secret material. Keep encrypted off-device backups and export your recipes separately. Do not mix search data from incompatible versions.

## Connections

Salt Rim serves the interface and routes API and search requests through the same authenticated origin. The API and search service run on an internal network. External recipe imports, remote media, notifications and upstream version checks may not work. The browser may follow external links you open. Never expose the internal services directly.
