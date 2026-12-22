# Rackula on Umbrel

Plan a new rack or document the one you already have. This independent package runs [Rackula 26.12.2](https://github.com/RackulaLives/Rackula/releases/tag/v26.12.2) with its storage API on AMD64 and ARM64.

## First layout

1. Open Rackula from Umbrel over HTTPS. If prompted, trust your Umbrel certificate on this device.
2. Select **Add a rack**. Under **Edit**, set the rack name, height and width. Double-click the layout tab to rename the plan.
3. Search **Devices** for a model and drag it onto a free unit. Press **I** to cycle through labels, equipment images and both together. Press **F** to fit the racks on screen.
4. Wait for **Saved · Server** before closing the tab. To continue on another device, open **Layouts** and select the saved plan.
5. Press **Ctrl+K** or **⌘K** and search for **Export**. Choose PDF, PNG, JPEG or SVG for a diagram, or CSV for an equipment list.

## Access and storage

Keep **Require Umbrel login** enabled. The editor and all API routes share the Umbrel login. Anyone with access can read, change or delete every layout. There is no second account or per-user storage. Treat share links and QR codes as copies of the plan. Check hostnames, addresses and notes before sharing them.

The default limits are 100 layouts and 50 custom device images per layout. Change them in the app settings on Umbrel. Only the API writes to disk. It stores YAML files, custom images and conflict snapshots together under `data/rackula`. Stop Rackula before backing up or restoring the whole directory and keep UID and GID 1000. An exported PDF or CSV only captures the selected view or list.

## Package details

Umbrel serves the app on port 28397. The proxy reaches the web container on a dedicated network. A second, internal network connects the web container to the storage API. Neither application container publishes a host port. Both use a read-only root filesystem, drop Linux capabilities and prevent privilege escalation.

The web service starts the upstream entrypoint with a temporary nginx template. It forwards the private write token for conflict snapshots as well as layout and image updates, accepts images up to 5 MiB and leaves host-wide HTTPS policy to Umbrel. The token is derived for this installation and stays on the server.

[Source and logo](https://github.com/RackulaLives/Rackula/tree/feabe88cafe6297e1fad34cc25e20fcb2041b83c) by Gareth Evans and contributors, distributed under the [MIT license](LICENSE). The icon uses the [official Rackula mark](https://github.com/RackulaLives/Rackula/blob/v26.12.2/static/brand/logo-mark.svg) on the project’s dark background. The gallery shows sample layouts in the packaged editor.
