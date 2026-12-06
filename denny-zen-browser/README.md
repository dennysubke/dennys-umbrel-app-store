# Zen Browser on Umbrel

A Firefox-based browser with workspaces and split views

Open **Zen Browser** from your Umbrel dashboard and sign in to Umbrel if prompted. On first launch, follow Zen’s welcome screen. Every device that opens this app connects to the same desktop and browser profile, including its open tabs and signed-in websites.

## HTTPS access

Umbrel opens the desktop over HTTPS. If your device asks you to trust a certificate, follow the instructions for that device in **Umbrel Settings → Advanced settings → Network → HTTPS access**, then reopen the app. A typical local address is `https://umbrel.local:8491`.

[Umbrel HTTPS setup](https://umbrel.com/support/basics/accessing-your-umbrel-over-https)

## Tabs and downloads

Use the workspace selector in Zen’s sidebar to give a project its own set of tabs. To split the view, drag a second tab from the sidebar to the left or right edge of the current page. Drag the divider to adjust the widths.

Downloads saved to Zen’s default **Downloads** folder appear in **Umbrel Files → Downloads → Zen Browser**. To use a different folder, open **Zen Browser → App settings → Folder access** in Umbrel and change **Download folder**. Existing files stay in the folder where you saved them.

Zen keeps its profile in the app’s `data/config` directory. Stop the app before manually copying its profile, and include the selected downloads folder if you want to back up downloaded files as well.

[Zen Browser](https://zen-browser.app/) · [Zen user manual](https://docs.zen-browser.app/user-manual) · [LinuxServer.io image](https://github.com/linuxserver/docker-zen)
