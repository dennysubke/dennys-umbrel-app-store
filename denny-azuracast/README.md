# AzuraCast on Umbrel

[AzuraCast 0.24.1](https://github.com/AzuraCast/AzuraCast/tree/0.24.1) runs a radio studio on your Umbrel. Schedule music with Liquidsoap AutoDJ, broadcast from a browser and listen through Icecast. The package uses the upstream image for Linux AMD64 and ARM64.

## Put your first station on air

1. Install **AzuraCast** from Denny’s Umbrel App Store. Open it from Umbrel and allow a few minutes for the database to initialize. Trust the Umbrel HTTPS certificate on devices you use with the station.
2. Create the first AzuraCast account using an email address and a unique password. This account becomes the super administrator. Store the password securely. The package has no outbound mail server configured.
3. Give your station a name. For example, **Northwave** gets the short name `northwave`. Keep **Icecast** and **Liquidsoap** selected for a local station.
4. Set **Site Base URL** to the address you opened, including the port. The usual value is [https://umbrel.local:18495](https://umbrel.local:18495). Keep **Prefer Browser URL** and **Use Web Proxy for Radio** enabled. Umbrel handles HTTPS.
5. Open **Music Files**, upload tracks you have permission to broadcast and add them to an enabled general rotation playlist.
6. Select **Start Station** in the station sidebar, choose **Restart Broadcasting** and confirm. Creating the station alone leaves it off air. Wait until both Icecast and AutoDJ are running, then open the player to check the stream.

For live shows, enable **Allow Streamers / DJs** in the station profile, create a DJ account and open **Web DJ**. Allow microphone access if you want to speak on air. The DJ needs access through Umbrel as well as a station account. Use the web uploader for music. This package does not publish SFTP or direct encoder ports for external clients.

## Let someone listen without a login

By default, the Umbrel login protects the studio, player, API and audio. To share **one station’s audio** while keeping the studio private, open the app settings in Umbrel and set **SHARED_STATION** to the station’s short name, for example `northwave`. Save the change and wait for the app to restart. In the direct stream URL, replace `/listen/` with `/stream/`.

| Example path on your Umbrel | Access |
| --- | --- |
| `/public/northwave` | Player page with Umbrel login |
| `/listen/northwave/radio.mp3` | Original stream with Umbrel login |
| `/stream/northwave/radio.mp3` | Direct audio without a login only while `northwave` is shared |

For this example the shared link is [https://umbrel.local:18495/stream/northwave/radio.mp3](https://umbrel.local:18495/stream/northwave/radio.mp3). Anyone who can reach the address can play the shared station’s supported mounts, including mounts hidden from its player. The link can be forwarded. Clear **SHARED_STATION** and save to turn sharing off. Keep the Umbrel login enabled.

Sharing accepts GET and HEAD for a single mount filename ending in `.mp3`, `.ogg`, `.opus`, `.aac`, `.m4a` or `.flac`. Use letters A–Z, digits, underscores or hyphens in the short name and filename stem. The public route excludes HLS, Web DJ, administration, the API and player pages.

The local address works for devices that can reach your Umbrel and trust its certificate. No Internet tunnel or port forwarding is created. For Internet listeners, use a public HTTPS reverse proxy that forwards only the chosen stream path to your Umbrel over trusted HTTPS. Disable buffering for the stream and allow long connections. Keep setup and administration private.

## Storage, updates and backups

- [AzuraCast’s minimum requirements](https://www.azuracast.com/docs/getting-started/requirements/) include 2 GB of RAM and 20 GB of storage. Leave extra room for music, recordings, backups and other apps. Transcoding more streams uses additional CPU.
- The app data root contains `stations` for media and station configuration, `mysql` for the database, `backups` for local archives and `uploads` for uploaded assets. The other upstream storage directories persist certificates, service keys, geolocation data and optional broadcast tools.
- Create a [backup](https://www.azuracast.com/docs/administration/backup-and-restore/) in the AzuraCast administration panel before updating or uninstalling. Download a copy to another device. If you exclude media, back it up separately. Stop the app before copying raw database files.
- Update through Umbrel. The built-in web updater is disabled. Neither container needs the Docker socket. Umbrel derives the two MariaDB passwords independently from the installation secret. Keep this secret when restoring a raw data directory.

## Troubleshooting

If a link loses its port, check the Site Base URL and the radio proxy setting. A 404 on the shared path usually means the short name, mount or sharing setting does not match. If the private link also fails, check the station services, playlist contents and pending changes before retrying.

[AzuraCast documentation](https://www.azuracast.com/docs/) · [Streamers and DJs](https://www.azuracast.com/docs/user-guide/streamers-and-djs/) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
