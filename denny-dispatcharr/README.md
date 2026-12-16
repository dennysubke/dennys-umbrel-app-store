# Dispatcharr on Umbrel

Bring your own IPTV channels, guide data and on-demand video into one library. This package runs the [official Dispatcharr 0.34.1 image](https://github.com/Dispatcharr/Dispatcharr/releases/tag/v0.34.1) on AMD64 and ARM64. No TV channels, guide data, movies or subscriptions are included. Use sources you’re authorized to watch and record.

## First setup

1. On your home network, trust the Umbrel HTTPS certificate and launch Dispatcharr from the dashboard. The usual address is [https://umbrel.local:9191](https://umbrel.local:9191). The first start initializes PostgreSQL and can take a few minutes.
2. Enter a username and a unique password, select **Create Account** and sign in. Email is optional. This first account is the administrator. Check the time zone in Settings before scheduling recordings.
3. In **M3U & EPG Manager**, add your M3U playlist or Xtream Codes (XC) provider. Enable the groups you want and refresh the source. Add the corresponding XMLTV guide if your provider supplies one separately.
4. In **Channels**, select streams, create channels and match their guide listings. Assign alternate streams to the same channel for failover. Open **TV Guide** to watch a program or schedule a recording. You can manage recordings in **DVR**.

## Connect a player

Keep **Require Umbrel login** enabled. Under **System → Users**, create a **Streamer** user for the player, restrict its channel profiles if needed and set a separate **XC Password** under **API & XC**. Use the app’s HTTPS address, that username and its XC password in the player’s Xtream Codes settings. Choose MPEG-TS for a first test. The player must resolve your Umbrel hostname and trust its certificate.

For players with separate playlist and guide fields, substitute your hostname and the Streamer credentials in these URLs.

| Field | Address |
| --- | --- |
| M3U | `https://umbrel.local:9191/get.php?username=USER&password=XC_PASSWORD&type=m3u_plus&output=ts` |
| XMLTV | `https://umbrel.local:9191/xmltv.php?username=USER&password=XC_PASSWORD` |

Treat playlist URLs and HLS session links as passwords. Anyone with a link can use it while it is valid. Change the XC password to replace player credentials. Avoid port forwarding and use a separate account per player.

The Umbrel login covers the web interface, management API, plain M3U and EPG exports, raw stream proxy and HDHomeRun endpoints. External players use Dispatcharr’s authenticated XC endpoints and temporary HLS session links. Some artwork requires an Umbrel session. Clients that only support HTTP, rely on HDHomeRun discovery or use the plain export links may have trouble connecting.

## Storage and playback

The image runs PostgreSQL, Redis, the web interface and background jobs together on a dedicated Docker network. Umbrel supplies the database password and Dispatcharr generates its own signing key. The package publishes no raw host ports. External IP lookup is disabled.

The entire `/data` directory persists under `data/dispatcharr`, including the database, signing key, provider credentials, uploaded files and DVR recordings. Umbrel backups skip regenerated cache files and logs. Recordings can be large. Monitor free space and remove old recordings in the DVR. Stop Dispatcharr before making a manual copy of the complete data directory. Keep backups private.

Use direct playback where possible. Umbrel grants access to supported GPUs for optional hardware transcoding. Choose a compatible stream profile in Dispatcharr if needed. CPU transcoding can be demanding. The package starts with two web workers and up to two background workers. Adjust both in Umbrel app settings to suit your device.

[Dispatcharr documentation](https://dispatcharr.github.io/Dispatcharr-Docs/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
