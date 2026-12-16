# Zerobyte on Umbrel

[Zerobyte 0.46.0](https://github.com/nicotsx/zerobyte/releases/tag/v0.46.0) gives you a web interface for encrypted Restic backups. This package runs on umbrelOS 2.0 or later on AMD64 and ARM64.

## Set up your first backup

1. Open Zerobyte from Umbrel over HTTPS, usually at `https://umbrel.local:4097`. Trust your Umbrel certificate and keep **Require Umbrel login** enabled. Create the first Zerobyte administrator with your own email address, username and password.
2. Confirm your password and download **restic.pass**. Store the recovery key securely away from your Umbrel. Your sign-in password cannot unlock a Restic repository.
3. In Umbrel, open Zerobyte’s **Settings → Folder access**. Pick the folder to protect and a separate drive for local backups. For network storage, connect the share in Files first. Under **Environment variables**, change `TZ` from `Etc/UTC` to your time zone, for example `Europe/Berlin`. Save before you create the job.
4. In Zerobyte, select **Sources → Create Source → Directory** and choose `/source`. Use the folder itself or a subfolder. Selecting the container root would include other directories.
5. Under **Repositories**, create a **Local** repository at `/backups`. Zerobyte creates a subfolder for each repository. Alternatively, configure a remote target such as S3-compatible storage or SFTP.
6. In **Backups**, create a job, select the source and repository, then set the schedule and retention rules. Click **Backup now** and check that a snapshot appears.

## Folder access

| Umbrel setting | Default in Files | Zerobyte path | Access |
| --- | --- | --- | --- |
| Backup source | Home/Zerobyte/Source | `/source` | Read only |
| Local repositories | Home/Zerobyte/Backups | `/backups` | Read and write |
| Restored files | Home/Zerobyte/Restore | `/restore` | Read and write |

All three defaults start on your home drive. A copy on the same drive helps with accidental edits but cannot survive a drive failure. Keep the three folders separate. Never place the repository or restore folder inside your source. Only files readable by the Umbrel Files user are accessible.

Changing a folder changes the mount. It does not move your files. Pause jobs and move an existing repository in full before pointing its mount at a new drive. An unavailable share or an empty source should be investigated before running the next backup.

## Restore and recovery

Open a snapshot, choose **Restore → Custom location**, select `/restore` and restore a test file. Compare it with the original in Files before replacing anything. The source mount is read-only, so use the custom location for every restore.

The default repository and restore folders live in Files outside the app’s private data. Removing the app removes its settings and local database. Save a separate encrypted configuration export (`.zbex`) and its passphrase before moving to another Umbrel. Keep any custom passwords for imported repositories separately. The organization recovery key only opens repositories that use it.

## Package details

Umbrel handles HTTPS and authentication on port 4097. Its proxy reaches Zerobyte on port 4096 over a dedicated network. The public URL uses the local name advertised by Umbrel and the manifest port. If you also use a different trusted HTTPS address, add its exact origin, including the port, to `TRUSTED_ORIGINS`. Keep the service off the public internet.

The upstream image is pinned to its multi-platform digest. It runs as UID and GID 1000 with a read-only root filesystem. Umbrel supplies the installation-specific application secret. The database, settings and Restic cache live under `/var/lib/zerobyte` in the app data folder. Umbrel backups skip the disposable Restic cache.

Zerobyte has no Docker socket, FUSE device or mount privileges. Use Umbrel’s folder picker for shares and drives. In-app mounting of remote sources is unavailable. This package protects selected files, not a live system image or running application databases.

[Quick start](https://zerobyte.app/docs/quickstart) · [Recovery keys](https://zerobyte.app/docs/guides/recovery-key-and-repository-passwords) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
