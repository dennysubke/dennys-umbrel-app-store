# ExcaliDash on Umbrel

[ExcaliDash 0.7.1](https://github.com/ZimengXiong/ExcaliDash/releases/tag/v0.7.1) saves Excalidraw drawings, images, collections and previous versions on your Umbrel. This is a separate workspace. Use **Import drawings** to bring over existing `.excalidraw` files.

## Create the first account

1. Open ExcaliDash from your Umbrel dashboard. Use the HTTPS address with your Umbrel hostname and port 28407. Trust the Umbrel local certificate on each device. The app checks this hostname on sign-in and saves.
2. Keep **Require Umbrel login** on. In ExcaliDash, choose **Enable Authentication**. The registration page will ask for a one-time code.
3. In a second tab, open the ExcaliDash app settings in Umbrel and choose **Advanced → View logs**. Copy the most recent **One-time admin setup code** from the backend. The code expires after 15 minutes. Restart ExcaliDash in Umbrel to get a new code if needed.
4. Return to the registration page and enter your name, email, password and code. Choose **Create account**. Use **New Drawing** to start a sketch.

## Work together

In the account menu, choose **Admin** to create individual accounts. Open a drawing and select **Share** to choose who can view or edit it. For live editing, open the same drawing on both devices. Umbrel login also protects shared links by default.

To let other people sign in directly on a trusted LAN, first finish administrator setup and confirm that ExcaliDash authentication is enabled. You can then turn off **Require Umbrel login** for this app in Umbrel. Keep your Umbrel password private. Restore the Umbrel login requirement before resetting accounts. If you choose **Keep Disabled**, everyone who can reach the app shares the same workspace.

## History and backups

Use the clock icon in the editor to review or restore a saved version. In the Umbrel app settings you can adjust the following options.

| Setting | Default | Effect |
| --- | --- | --- |
| `SNAPSHOT_RETENTION_DAYS` | 2 | Keep older drawing versions for 2, 7, 14 or 30 days. |
| `BACKUP_SCHEDULE` | Empty | Enter `0 4 * * *` for a daily SQLite copy at 04:00 UTC. Clear the setting to stop scheduled copies. |
| `BACKUP_RETENTION_DAYS` | 14 | Keep scheduled copies for 3, 7, 14 or 30 days. |

The full database lives in `data/workspace/dev.db`. Scheduled copies go to `data/workspace/backups` on the same drive and contain private account and drawing data. Keep a separate Umbrel backup on another device. Stop the app before copying the whole workspace manually.

## Runtime

The official [frontend](https://hub.docker.com/r/zimengxiong/excalidash-frontend) and [backend](https://hub.docker.com/r/zimengxiong/excalidash-backend) images are pinned to multi-platform digests for AMD64 and ARM64. Umbrel forwards the app route to nginx on 8080. nginx serves the editor and proxies API and Socket.IO traffic to one backend on port 8000. There are no direct host port mappings.

A one-time permission step changes the owner and mode of the workspace directory for UID 1001. Both servers run without root privileges on a private network. The backend stores pasted images in SQLite and handles live editing locally. The frontend accepts requests up to 50 MiB. Umbrel derives distinct secrets for login sessions, CSRF protection and API keys. The package disables outbound update checks.

[Documentation](https://excalidash.xyz) · [Source and LGPL-3.0 license](https://github.com/ZimengXiong/ExcaliDash/tree/v0.7.1) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
