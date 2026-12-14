# Linkding on Umbrel

A bookmark manager with tags, notes and a reading list

## First sign-in

1. Open Linkding on the Umbrel dashboard. Use the hostname on your Umbrel HTTPS certificate, usually `https://umbrel.local:9095`. Trust the local Umbrel certificate on each device.
2. Sign in as `admin` with the password shown under **Default credentials** in Umbrel.
3. Choose **Settings → General → Change password** and save the new password. Umbrel continues to show the initial password. Restarting Linkding preserves your change.

Linkding handles authentication so extensions and feed readers can connect. Keep the service on a trusted network. Create separate accounts under **Settings → Admin**. Bookmarks stay private unless you enable sharing and choose which ones to share.

## Bring your bookmarks

Export bookmarks from your browser as HTML. Open **Settings → General → Import** and upload that file. Under **Export**, you can download a copy in the same format.

For Firefox or Chrome, open **Settings → Integrations**. Install the extension, create an API token for that browser and copy it while it is visible. Enter the full HTTPS address of Linkding and the token in the extension. Keep tokens and private feed URLs secret. You can revoke each token separately.

## Save local copies of pages

The package includes the official Plus image. In **Umbrel → Linkding → Settings**, set `LD_ENABLE_SNAPSHOTS` to `True` to enable local HTML and PDF snapshots. Review automatic capture in Linkding under **Settings → General**. Allow at least 1 GB of RAM for Chromium and extra disk space for saved pages. Leave snapshots off on smaller systems or when other users can submit untrusted links. Embedded resources can reach your local network.

Linkding can contact bookmarked sites to fetch metadata. The separate Internet Archive option sends URLs to an external service. Leave that option disabled for private links.

## Backup and restore

Stop Linkding before a manual backup. Copy the entire `data` directory, including hidden files, the SQLite database, signing key, task queue, icons, previews and saved pages. Restore the directory with its permissions intact while the app is stopped. An HTML export omits accounts, tokens and saved page files.

The package runs on AMD64 and ARM64. No other Umbrel app is required. The web service has its own Docker network and reaches the browser only through Umbrel's app proxy. No container publishes a host port directly.

[Source](https://github.com/sissbruecker/linkding) · [Extensions](https://linkding.link/browser-extension/) · [Archiving](https://linkding.link/archiving/) · [License](https://github.com/sissbruecker/linkding/blob/v1.47.0/LICENSE.txt)
