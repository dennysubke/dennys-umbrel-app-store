# Vivaldi on Umbrel

A customizable web browser with tab tiling and workspaces

Open **Vivaldi** from the Umbrel dashboard. Sign in to Umbrel if prompted. The app streams a single browser desktop from your server over HTTPS. If your device asks you to trust Umbrel's certificate, follow the [Umbrel HTTPS instructions](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) and open the app again.

## Browsing

- Add bookmarks to **Speed Dial** to open them from the Start Page.
- Open the **Workspaces** menu in the tab bar to keep sets of tabs together.
- Select two tabs and choose **Tile Tabs** from the context menu to compare pages in one window.

## Profile and downloads

Vivaldi keeps its profile under `data/config`. Stop the app before copying this folder for a manual backup. Protect it like a signed-in device.

Files you save to the browser's default Downloads directory appear in **Umbrel Files → Downloads → Vivaldi**. To change the destination, open **App settings → Folder access → Download folder**. Choose a dedicated folder. Vivaldi can read and write its contents. Existing downloads stay in the previous folder and need a separate backup.

## Privacy and access

Anyone who can open this app uses the same desktop, including its browsing history, open tabs and signed-in sessions. Keep Umbrel authentication enabled and restrict access to trusted devices. Do not expose the desktop directly to the internet.

The [LinuxServer.io launcher](https://github.com/linuxserver/docker-vivaldi/blob/946ea968fd317ce85cd393d851aa3b5642b4da8b/root/usr/bin/wrapped-vivaldi) uses `--no-sandbox` and `--password-store=basic`. Use trusted sites and avoid storing sensitive credentials in this profile. Websites see connections coming from the server's network.

The package uses LinuxServer.io's multi-architecture image for AMD64 and ARM64. Only the authenticated Umbrel proxy connects to the desktop network. Desktop sharing, terminal access, microphone and webcam forwarding are disabled.

[Vivaldi Help](https://help.vivaldi.com/) · [Container documentation](https://docs.linuxserver.io/images/docker-vivaldi/) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
