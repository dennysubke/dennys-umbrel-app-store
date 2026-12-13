# Mindwtr on Umbrel

A personal task planner with offline access and private sync

## Get started

Open Mindwtr from your Umbrel dashboard and trust the local HTTPS certificate on this device. Choose **Start using Mindwtr** to try a guided project or **Skip for now** to start with an empty Inbox. Add a task, assign a project and choose a next action. Open **Focus** to plan today.

Mindwtr works locally without an account. Each browser profile keeps its own copy. **Until you enable sync, clearing browser data can erase your only copy.** To use the app offline, reload it once while connected and open the views you will need. You can install the web app from a supported browser.

## Sync to your Umbrel

1. Copy the **password** under Mindwtr’s **Default credentials** in Umbrel. This is your private access token. Keep your Umbrel sign-in password separate.
2. Select **Set up sync** on the welcome screen or go to **Settings → Sync**. Choose **Self-hosted**.
3. Check the suggested HTTPS address. On a device named umbrel it is normally `https://umbrel.local:8978`. Use the full address shown when you open the app, without a view, path or query string. Mindwtr adds `/v1/data` automatically.
4. Paste the password into **Access token** and select **Save Self-Hosted**. A check before you enter the token may report “Unauthorized”. After saving, check for **Sync completed**. Use **Sync now** to check again.
5. On another device, install [Mindwtr](https://mindwtr.app/#download) or open the web app. Connect to the same network and use the same address and token. If you have existing tasks, export a backup before the first sync.

Each device must resolve the Umbrel hostname and trust its certificate. Some mobile clients require a certificate from a publicly trusted authority. If your client rejects the certificate, try the browser on that device. Keep HTTPS enabled.

## Privacy and storage

- The Umbrel login protects the web interface. Native clients use the Mindwtr API directly. The package provides one personal workspace. Anyone with the token can read and change its data. A calendar subscription URL also grants read access to that feed.
- The web app keeps local data even after you sign out of Umbrel. Use separate browser profiles on shared computers. Only enable **Remember token on this browser** on a trusted device. Otherwise, you may need to enter the token again in a new session.
- The default upload limit is 50 MB per attachment. You can lower it in Umbrel’s app settings. The limit applies to individual uploads. It does not cap total disk use.
- Before a backup, sync each device and export any unsynced tasks from **Settings → Data**. For a server backup, stop the app and copy the entire `data/cloud` folder, including attachments. Keep the token and the Umbrel recovery information private. Restore the folder while stopped with its original ownership, permissions and Umbrel secrets. Mindwtr identifies the dataset by the token. On a different Umbrel with a new token, use an export to move your tasks.

## Package details

This package uses the official [Mindwtr 1.3.9](https://github.com/dongdongbh/Mindwtr/releases/tag/v1.3.9) web and Cloud images pinned by multi-architecture digest for AMD64 and ARM64. The bundled Nginx serves the PWA and forwards the sync API on the same origin. Only the API, its health probe and the service worker bypass the Umbrel login. The sync server runs on an internal Docker network and stores its files in movable Umbrel app storage. Neither service publishes a host port directly.

[Upstream source and AGPL-3.0 license](https://github.com/dongdongbh/Mindwtr/tree/v1.3.9) · [Self-hosting guide](https://github.com/dongdongbh/Mindwtr/blob/v1.3.9/docker/README.md) · [Store gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-mindwtr) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
