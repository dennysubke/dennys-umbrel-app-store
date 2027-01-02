# Stump on Umbrel

A private library and reader for comics, manga and digital books

## First login

1. Keep **Require Umbrel login** on. Trust the local certificate, open [Stump](https://umbrel.local:6976/) and sign in to Umbrel. Adjust the hostname if needed.
2. Register the first user immediately. This account owns the server. Choose a unique password and sign in to Stump. No default credentials are supplied.
3. In Umbrel Files, copy books you own into **App Data → denny-stump → data → books**. Group the files by series. Create a library pointing to `/data` and start a scan. Open a book in the web reader.

## Access and storage

Only the app's own `data/books` and `data/config` are mounted. Both are writable. Keep original files elsewhere and use copies here. Stop the app before backing up these folders together. Restore both with their original permissions. If a scan is empty, check file permissions, supported formats and the path inside the container.

## Beta limitations

Database migrations may change between beta versions. Keep a tested backup before upgrading. External readers using OPDS may not understand Umbrel login. Use the web reader rather than disabling the login gate. No public port or remote access is configured beyond the Umbrel proxy.

See the [installation guide](https://www.stumpapp.dev/docs) and [release](https://github.com/stumpapp/stump/releases/tag/v0.1.16).
