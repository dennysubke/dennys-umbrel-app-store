# TypeType on Umbrel

Watch videos in a browser and keep your playlists, subscriptions and history on your own server. This package includes the web player, Go server, playback service, Twitch service and downloader from [TypeType 1.24.1](https://github.com/TypeType-Video/TypeType/releases/tag/v1.24.1). All five images, PostgreSQL and Redis are pinned by digest for AMD64 and ARM64.

## First launch

1. Open TypeType from Umbrel. If you use the default hostname, the address is [https://umbrel.local:28402](https://umbrel.local:28402). Trust Umbrel’s HTTPS certificate on the device. Allow time for the initial image downloads.
2. Keep **Require Umbrel login** enabled. Enter your name, email and a new password to create the first TypeType account. This account becomes the administrator. Check registration and guest settings before inviting anyone else.
3. Import your subscriptions during setup or open **Data transfer** later. Choose a provider in the top bar to browse videos and live streams.

Use the web app on computers and phones. Native clients and external feed readers cannot complete the Umbrel login step. The server accepts the HTTPS origin for your Umbrel hostname and port. If registration fails, open the app from Umbrel and check that the hostname matches the certificate.

## Playback and downloads

The server contacts external video providers. Playback can vary by region, network and provider availability. No external account is preset. Twitch support is included. The optional recommendation service and remote YouTube browser login are disabled.

Downloads use the downloader’s local filesystem backend. One job runs at a time. The downloader reserves the greater of 10 GiB or 20% of the volume as free space. Save completed files to your device and delete unwanted jobs in TypeType. Local output files can remain on disk until their jobs are removed.

## Storage and recovery

- `data/postgres` contains accounts, history, subscriptions, playlists, settings and download records. The two databases have separate owners. The initialization script runs only on a fresh PostgreSQL data directory.
- `data/downloads` holds working files and finished media. Redis caches temporary data in memory.
- Use Umbrel backups and retain your Umbrel recovery information. If making a manual copy, stop TypeType first and copy the complete data directory. Database passwords, session secrets and encryption keys depend on your original Umbrel seed. A copy of the data directory alone will not restore those keys on a new installation.

Only the web service sits behind the Umbrel proxy. No application container publishes a host port. PostgreSQL and Redis run on a private internal network. Chromium has its own shared memory. The app needs neither the Docker socket nor privileged access.

## Sources

[Upstream documentation](https://typetype-video.github.io/Docs-TypeType/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [TypeType repository](https://github.com/TypeType-Video/TypeType/tree/v1.24.1) supplies the logo design and gallery screenshots under the accompanying MIT notice. The separately distributed [web](https://github.com/TypeType-Video/TypeType-Frontend), [server](https://github.com/TypeType-Video/TypeType-Server), [token](https://github.com/TypeType-Video/TypeType-Token), [live](https://github.com/TypeType-Video/TypeType-Live) and [downloader](https://github.com/TypeType-Video/TypeType-Downloader) components retain their own licenses.
