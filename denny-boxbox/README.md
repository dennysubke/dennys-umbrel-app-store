# BoxBox on Umbrel

A file manager for browsing, editing and sharing files

Open BoxBox from your Umbrel dashboard and sign in as `admin` with the password in the app’s credentials. Select the **BoxBox** drive in the sidebar. Files you upload there also appear under **Umbrel Files → Downloads → BoxBox**.

## Choosing a folder

To browse an existing collection, open **BoxBox → Settings → Folder access** in Umbrel and choose the folder for **BoxBox drive**. BoxBox can create, edit and delete files there. Before switching folders, revoke any active shares. Share links refer to paths within the drive, so a link could otherwise open a file of the same name in the new folder.

## Sharing

Right-click a file or folder and choose **Share file…** or **Share folder…**. Select the expiry and, for folders, the access level. Choose **Create link** and copy the link. Recipients can open it without a BoxBox account. To share outside your LAN, open BoxBox at your externally reachable HTTPS address and copy the link from there.

The **Upload only** folder option allows recipients to add files and to view and download the folder’s contents. Use a separate folder for each recipient when collecting files that others should not see.

## Backups

Back up the selected drive folder and the BoxBox app data together. The drive holds your documents. The app’s `data/state` directory holds share records, settings and sessions, and `data/uploads` holds temporary upload chunks. Umbrel derives the administrator password and signing key from its installation seed.

[BoxBox documentation](https://boxbox.radhey.dev/docs/) · [BoxBox 0.4.0 release](https://github.com/jR4dh3y/BoxBox/releases/tag/v0.4.0)
