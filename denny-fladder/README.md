# Fladder on Umbrel

A Flutter web player for your Jellyfin library

## Connect to a library

Open Fladder over Umbrel HTTPS. Use the address of a trusted Jellyfin server reachable from the browser, not a Docker service name. Use HTTPS with a trusted certificate. If necessary, allow the exact Fladder origin in your server’s cross-origin settings. Never disable authentication. An app proxy login page is not a Jellyfin API. Use a dedicated account without server administration privileges.

## Data and recovery

The web client has no server-side library or persistent volume. Browser storage may contain session data and preferences. Sign out before using a shared device. Revoke lost sessions on Jellyfin and clear this origin’s site data. Back up media, metadata and watch history on Jellyfin. Reinstalling this frontend does not restore browser preferences.

The rootless upstream image serves its bundled CanvasKit runtime locally. The startup command selects that path in the Flutter loader; the browser may still request external fallback fonts. Check browser codec support and Jellyfin transcoding settings if playback fails.
