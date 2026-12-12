# OpenList on Umbrel

A file manager for local folders and cloud drives

## First sign-in

Open **OpenList** from the Umbrel dashboard. Trust the local HTTPS certificate on each device. Sign in as `admin` with the password from **Default credentials** in Umbrel. Change it in **Manage → Profile**. The initial password is used once, so keep your new password somewhere safe.

Open **Local** to upload files immediately. This folder belongs to the app. It starts empty and guest access is disabled. OpenList handles login for the web interface and WebDAV.

## Connect storage

- **Cloud drives** — In **Manage → Storages → Add**, choose a driver, enter a unique mount path such as `/Drive` and follow the [provider instructions](https://doc.oplist.org/guide/drivers/). Each connection uses its own credentials.
- **An existing Umbrel folder** — Select **Folder access → Umbrel files** in the Umbrel app settings and save. In OpenList, choose **Manage → Storages → Add**, select **Local**, set **Mount Path** to `/Umbrel` and **Root folder path** to `/umbrel`. Save and open **Home → Umbrel**. The paths are case-sensitive. OpenList can edit and delete files in the selected folder. Review users and revoke old share links before changing the folder.
- **WebDAV** — Append `/dav/` to the app’s HTTPS address, for example `https://umbrel.local:5244/dav/`. Use the hostname from your dashboard and trust the Umbrel CA on the client. The initial account has read access over WebDAV. For regular use, create a separate account under **Manage → Users**, restrict its base path and grant **WebDAV read**. Enable **WebDAV manage** only for accounts that need write access. See the [WebDAV guide](https://doc.oplist.org/guide/advanced/webdav).

For sharing, choose a password and expiration date. A link using your local Umbrel hostname only works for recipients who can reach that address and trust its certificate. Keep administrator access private. An administrator can connect new storage and access the app’s configuration.

## Backups and removal

Stop OpenList before making a manual backup. Copy the complete app data root, including hidden files. Keep the backup private because it contains storage credentials.

| Directory | Contents |
| --- | --- |
| `data/config` | Configuration, SQLite database, users, connections, indexes and installation state |
| `data/files` | Files uploaded to **Local** |

Back up connected storage separately. Save a copy of **Local** before uninstalling. Removing app data also removes the files in **Local**.

This community package uses the [upstream OpenList image](https://hub.docker.com/r/openlistteam/openlist) for Linux AMD64 and ARM64. [Source code](https://github.com/OpenListTeam/OpenList) · [Documentation](https://doc.oplist.org/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [OpenList icon](https://github.com/OpenListTeam/Logo) by the OpenList Team is used under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
