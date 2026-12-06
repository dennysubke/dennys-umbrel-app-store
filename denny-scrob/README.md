# Scrob on Umbrel

Scrob keeps a viewing diary for movies and TV, with personal ratings, lists and playback history from Jellyfin, Plex or Emby.

## First launch

1. Open **Scrob → App settings → Default credentials** in Umbrel and copy the password. Open Scrob and enter it in the **Setup token** field when creating the first account. Choose your own username, email address and sign-in password. This account becomes the administrator.
2. In Scrob, open **Settings → General** and add your **TMDB Read Access Token** for library sync, movie search, posters and metadata. You can get a read token from your TMDB account. [TMDB API settings](https://www.themoviedb.org/settings/api)
3. Open **Connections → Media Players** and add your media server using a URL reachable from Scrob. Select the libraries and sync directions you want, then start a sync. For live playback updates, copy the webhook URL from the connection into the corresponding media server. The server must be able to resolve and trust the HTTPS address in that URL.

If you also installed the official Jellyfin app on this Umbrel, enter `http://jellyfin_server_1:8096` as its server URL in Scrob. For a Jellyfin webhook on the same Umbrel, replace the scheme, hostname and port in Scrob’s generated webhook URL with `http://denny-scrob_web_1:7330` and keep the path and query string. The two apps can then communicate on Umbrel’s Docker network.

## Accounts and storage

Further public registrations are closed by default. To allow other people to sign up, set **ENABLE_REGISTRATIONS** to **true** in Scrob's Umbrel app settings. Each person has their own watch history and lists.

Scrob uses HTTPS on port **7330**. Its bundled PostgreSQL 17 database and its application files are stored under the app's data directory in `data/postgres` and `data/scrob`. Stop Scrob before making a manual filesystem copy and keep both directories together. The signing key comes from Umbrel's app seed, so preserve your Umbrel recovery information with your backup.

[Scrob documentation for 2.42.0](https://github.com/ellite/scrob/tree/v2.42.0#readme)
