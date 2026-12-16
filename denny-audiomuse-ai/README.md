# AudioMuse-AI on Umbrel

[AudioMuse-AI 3.8.2](https://github.com/NeptuneHub/AudioMuse-AI/releases/tag/v3.8.2) finds tracks by sound in a music collection you already host. You can describe a mood, look up related artists or build a playlist connecting two songs. The web app and the analysis worker share a PostgreSQL database. They read audio through the music server API, so no shared music folder or second copy of the library is required.

## Connect your music server

1. Install AudioMuse-AI and open it from Umbrel over local HTTPS, normally at `https://umbrel.local:18008`. Trust the Umbrel local certificate and sign in to Umbrel if prompted.
2. In **Setup Wizard → Music Servers** choose **+ Add server**. Name the server, select its type and use an address reachable from the containers. Inside AudioMuse-AI, `localhost` refers to that container. For a remote server use a trusted HTTPS endpoint.
3. Enter the **music server credentials**. Select **Test connection**, choose the libraries to scan and click **Save server**. The first server becomes the default. Leave authentication enabled. If a form still asks for confirmation, choose **Save configuration**.
4. Sign in to **AudioMuse-AI** with `admin` and the password shown under **Default credentials** in Umbrel. To change it, go to **Administration → Users**. The initial password is used only to create the account. Keep your new password separately.
5. Under **Analysis and Clustering**, set **Number of Recent Albums** to `1` for a trial run and click **Start Analysis**. Watch the workers on the Dashboard. Set the number to `0` to scan the entire library. Already analyzed songs are skipped.

| Server | Address for the official app on the same Umbrel | What to enter |
| --- | --- | --- |
| Navidrome | `http://navidrome_server_1:4533` | Username and password, or an OpenSubsonic API key |
| Jellyfin | `http://jellyfin_server_1:8096` | User ID and API token |
| Plex | `http://<Umbrel LAN IP>:32400` | Plex token |

Emby uses a user ID and API token. Lyrion uses its server URL. For LMS by epoupon select Navidrome / OpenSubsonic and use an API key. Use a dedicated account with access to the intended libraries and permission to stream tracks. Saving playlists requires permission to create playlists. The built-in web interface works without a separate media server plugin. Umbrel login protects all browser and API routes, so external clients expecting a token alone cannot use the public app URL.

## Explore your collection

- Try **Text Search (DCLAP)** with a phrase like “acoustic guitar on a rainy morning”. Select **Playlist from Similar Song** to start with a track you already know.
- Choose **Song Path** to connect two tracks. After indexing enough music, use **Music Map** to explore groups of related songs.
- Use **Administration → Setup Wizard** to add more servers or enable additional models. The analysis covers all configured servers. Check the active server before sending it a playlist.

## Hardware and privacy

Use umbrelOS 2.0 or later, four CPU cores, at least 8 GB RAM and an NVMe SSD. The standard image supports AMD64 with AVX2 and ARM64. In a VM, make sure AVX2 is available to the guest on x86. The app image includes the models and is over 2 GB compressed. The web and worker containers share the image. Leave additional space for unpacking, the database and temporary audio.

Audio analysis runs on the CPU. Initial indexing can take hours. Whisper transcription is disabled initially to save CPU time. Lyrics already supplied by the server can still be analyzed. Enable Whisper under **Machine Learning Models** if needed. No external language model or lyrics service is configured by this package. Review what data you share before adding an external provider or installing a plugin. The optional recording search needs the neural fingerprint model, an analysis with that model enabled and HTTPS for browser microphone access.

Set `TZ` in Umbrel's app settings for scheduled tasks, for example `Europe/Berlin`. The default is UTC. Run long scans outside peak listening hours.

## Data and backups

- `data/postgres` holds accounts, server credentials, settings, the job queue and analysis results. The database password is derived separately from your Umbrel seed. The app generates and saves its own session secret.
- `data/web-plugins` and `data/worker-plugins` hold the separate plugin installations. The two temporary audio directories are excluded from backups. Search caches are rebuilt as needed.
- Protect your backups and retain your Umbrel recovery information. Back up your original music and playlists on the music server separately. Revoke dedicated server credentials when retiring this app.

If the setup test fails, check the URL, credentials and access to a populated library. If analysis stalls, check the Dashboard for both worker queues and confirm the server account can stream the original files.

[Upstream documentation](https://neptunehub.github.io/AudioMuse-AI/) · [Multiple servers](https://github.com/NeptuneHub/AudioMuse-AI/blob/v3.8.2/docs/MULTI_SERVER.md) · [Gallery credits](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-audiomuse-ai) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
