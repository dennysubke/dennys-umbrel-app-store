# Cobalt

A downloader for videos, audio and photos

Open Cobalt from the Umbrel dashboard. Paste a supported media link, select a format and start the download. The web app uses its own address to reach the bundled processing server.

## Upgrading from 11.5

If you previously configured a local server by hand, open **Settings → Instances** and switch off **use a custom processing server** in each browser where you configured it. Cobalt then uses the bundled server. Leave this setting enabled if you want to keep using a different processing server.

Direct API clients on your local network can still connect over HTTP to port `9013` on your Umbrel’s local hostname. The web app uses port `9009` and also serves the API at `/api`.
