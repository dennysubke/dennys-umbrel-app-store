# miniserve on Umbrel

A read-only window into one Downloads folder

## Read a folder from another device

Use Umbrel Files to put a few trusted documents into `Downloads/Miniserve`. Open miniserve through the Umbrel dashboard and refresh the listing. Search matches part of a name in the current folder, not document contents. Click a heading to change the sort order. Use Save link as to download files your browser would normally open.

## Access and storage

Every browser needs Umbrel login. Do not publish this port. Keep backups separately. The app has no separate accounts or database. It cannot upload or delete files. Only a new empty root-owned folder is assigned to UID 1000 by the networkless preparation step. The server sees a read-only mount. Do not add symbolic links, confidential material or active web content. Scripts are blocked, so the script-based theme picker is hidden. Manage files from Umbrel Files, not the web listing.

## Source

[miniserve](https://github.com/svenstaro/miniserve) is MIT licensed. This package uses the upstream Alpine image.
