# wallabag on Umbrel

Save a copy of an article now and read it later in a clean layout. Use tags, highlights and notes to keep track of what matters.

## First sign-in

1. Install **wallabag** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate on your device and open the app from the dashboard. The usual address is `https://umbrel.local:18526`.
2. Sign in as `wallabag` with the password in Umbrel’s **Default credentials**. The first visit opens Quickstart.
3. Go to the account menu and choose **Config → Password** to change it. Umbrel continues to show the original password. Replace the placeholder address under **Config → User information**. Public registration is disabled. An administrator can add accounts in **Users management**.

## Build a reading list

Use **+** to save an article URL. Sites that require a sign-in or render the article in JavaScript may return an incomplete copy. For an existing library, open **Import** and choose the matching source, such as a wallabag v2 JSON file or a Pocket export.

Open a saved article, select a passage and click the pencil to write a note. Star an article to keep it in **Starred**. Use **Export** in an article or list to download an EPUB, PDF or JSON file. The export only includes the scope you selected.

## Extensions, mobile apps and privacy

Use the same HTTPS address on a device that can resolve the Umbrel hostname and trusts its certificate. Some clients require a publicly trusted certificate. For clients that ask for a client ID and secret, open **API clients management**, create a client and copy that pair to the device. Sign in with your wallabag account. Keep the Umbrel owner password private.

The app uses its own login so clients can reach the OAuth API through the Umbrel proxy. Keep it on a trusted network. Shared links, feed URLs and locally cached images may be readable by anyone who can reach the server and has the URL. Remote images may be fetched directly by the reader’s browser. Local image downloading is optional under **Internal Settings**.

Outgoing email is disabled. Avoid email-based two-factor authentication. If you forget the password, run the following command in the Umbrel host terminal and enter a new password at the prompt. Substitute your current login if you renamed it.

```sh
sudo docker exec -it -u nobody denny-wallabag_web_1 php bin/console fos:user:change-password wallabag --env=prod
```

## Backup and updates

Stop wallabag before copying or restoring its entire `data` folder. Keep file ownership and permissions intact and protect your backup. The `wallabag` subfolder contains the SQLite database and any site credentials key. The `images` subfolder holds downloaded article images. An article export alone cannot restore accounts, credentials or application settings.

Both services use the [official wallabag image](https://github.com/wallabag/docker) pinned to the same multi-platform digest for [2.6.19](https://github.com/wallabag/wallabag/releases/tag/2.6.19). An offline setup service initializes the administrator before the web server starts. It runs database migrations on later starts and leaves user changes intact. A missing or empty database after setup stops startup so you can restore the backup.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-wallabag) shows example articles in wallabag with landscape photos from [Unsplash](https://unsplash.com/). The [icon](https://github.com/wallabag/wallabag/blob/2.6.19/web/img/appicon/apple-touch-icon-512.png) comes from wallabag.

[Documentation](https://doc.wallabag.org/) · [Source](https://github.com/wallabag/wallabag) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
