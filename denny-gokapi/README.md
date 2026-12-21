# Gokapi on Umbrel

[Gokapi 2.2.4](https://github.com/Forceu/Gokapi/releases/tag/v2.2.4) lets you send files with a download limit or expiry date and collect files through upload requests. The package uses the official multi-architecture image on AMD64 and ARM64.

## Send your first file

1. Open Gokapi from Umbrel. The default local address is `https://umbrel.local:53842/admin`. Sign in as **admin** with the app password shown by Umbrel. Gokapi sets up the account automatically on first start.
2. On **Upload**, choose how many downloads to allow and how many days to keep the file. The first limit reached ends the share. To protect a download, check **Password** and enter a separate password before uploading.
3. Drop the file into the upload area. Use the copy button in the file list to share the link. Send any download password separately. Keep the original file if you will need it later.

## Collect files from guests

Open **File Requests**, click **+**, enter a title and add a note for the sender. Limit the number of files, their size and the time the request stays open. Save and copy the request link. Anyone with that link and access to your server can upload within those limits. Guests cannot browse the files you have collected. Expand a request to review the uploads.

## Who can open a link?

Keep **Require Umbrel login** enabled. Management pages and the general API sit behind Umbrel login. Only the recipient pages, their resources and the transfer endpoints needed by guests are exempt. Treat links as private and revoke unused requests.

By default, links use your Umbrel's local hostname and port. The recipient's device must be able to reach it and trust its HTTPS certificate. For off-site sharing, arrange a reachable HTTPS address for the app on your own network first. Set **GOKAPI_PUBLIC_HOST** in Umbrel's Gokapi settings to the hostname, optionally with a port, such as `files.example.org` or `files.example.org:8443`. Leave out the scheme and path. Save and copy fresh links. Clear the setting to return to the local address.

The setting only controls the addresses printed on links. It does not configure DNS, open router ports or provision certificates. Keep the admin pages private and make sure any reverse proxy supports uploads in 10 MiB chunks.

## Storage and recovery

The offline initialization step creates the admin account with Gokapi's deployment command and generates a new storage key. Changing the link hostname preserves both the key and any password you have changed. The web service runs as UID 1000 on an isolated network with a read-only configuration. No shared folders or external database are required.

| App data directory | Contents |
| --- | --- |
| `data/config/` | Configuration, salts and the server-side encryption key |
| `data/files/` | Uploaded files, SQLite database, transfer log and temporary chunks |

Gokapi uses local server-side encryption. The server holds the key and decrypts downloads. Temporary uploads may contain plaintext. Allow extra space for large transfers. The app reserves 1 GiB of free space for new uploads.

Before a manual backup, stop Gokapi and back up **both directories together**. Protect the backup as carefully as the original files. Without the matching configuration and key, stored files cannot be recovered. An incomplete restore stops initialization to prevent overwriting existing data.

[Usage guide](https://gokapi.readthedocs.io/en/v2.2.4/usage.html) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
