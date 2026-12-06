# Soulbeet on Umbrel

A music discovery and library manager for Navidrome

## First sign-in

1. Install **Navidrome** from the official Umbrel store and open it to create your first account. If you already use Navidrome, Soulbeet uses that installation and its existing library.
2. Install **Soulbeet** and open it from the dashboard. Sign in as **admin** with the password under **Soulbeet → App settings → Default credentials**. The download connection and the **My music** folder are ready to use.
3. For Soulseek transfers, open Soulbeet’s **App settings** in Umbrel and enter your Soulseek username and password. Save the settings and let the app restart. Open **Search**, look up an album or track and choose the download action. You can follow its progress in **Active Transfers**.
4. Open **Navidrome** to play the imported tracks. To get personal recommendations, sign in to Soulbeet with your Navidrome listener account, add a folder under **Settings → Library** (for example `/music/Soulbeet/alex`) and turn on discovery for that folder. Play or star some tracks in Navidrome before generating a discovery playlist.

## Files and connections

| What | Where to find it |
| --- | --- |
| Music library | **Files → Downloads → music**. Both apps see this directory as `/music`. |
| Admin imports | **Files → Downloads → music → Soulbeet → admin**. Other listeners can create their own folders alongside `admin`. |
| Downloads in progress | Soulbeet’s private app data. The bundled slskd client and Soulbeet share the completed-download directory. |
| Incoming Soulseek connections | TCP **50379**. You can forward this port to your Umbrel if you want to receive incoming peer connections. |

Soulbeet connects to Navidrome and slskd inside Docker. The Soulbeet web app uses HTTPS on port **9765**. The slskd web interface and API are available only on the app’s Docker network. If you change **Folder access**, select the directory Navidrome scans so new imports appear in the player.

## Backups

Back up Soulbeet’s app data, Navidrome’s app data and your music folder. For a manual filesystem copy, stop both apps first. Keep Soulbeet’s `secret.key` together with `soulbeet.db` so the restored instance can read its stored credentials.

[Upstream documentation for 0.10.0](https://github.com/terry90/soulbeet/tree/v0.10.0#readme) · [Discovery guide](https://github.com/terry90/soulbeet/blob/v0.10.0/docs/discovery.md)
