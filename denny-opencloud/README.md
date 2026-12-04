# OpenCloud on Umbrel

A private cloud for syncing and sharing files

Install OpenCloud from Denny's Umbrel App Store on umbrelOS 2 or later. Trust the local HTTPS certificate from your Umbrel's settings on each client device. Open the app from the dashboard and sign in as `admin` with the password shown by Umbrel.

OpenCloud uses a fixed HTTPS address for sign-in and sync, for example `https://umbrel.local:8845`. The app redirects requests made by IP address or over HTTP to that address. Use the address in your browser after the redirect when connecting a desktop or mobile client. Your device and anyone opening a share link must be able to reach that hostname on the local network.

Files, accounts and settings are stored under the app's `data/` directory. Stop OpenCloud before backing up `config/` and `files/` together. Use a backup tool that preserves extended attributes, ownership and permissions. OpenCloud’s POSIX storage uses extended attributes for file metadata. Online office editing requires a separate office integration.

## Moving from the October 2025 preview

The retired test package used the same app ID with a different storage layout and fixed credentials. Before updating a working preview, download your files through the old instance, record your accounts and sharing permissions, and make a backup of the entire app directory while OpenCloud is stopped. Keep that backup outside the app directory. Install this release with fresh app data, create the accounts, upload the exported files and recreate the shares. If you have already updated and startup reports a preview or existing storage, keep the old directories intact and recover the files from the matching preview installation or backup.

[OpenCloud documentation](https://docs.opencloud.eu/) · [OpenCloud on GitHub](https://github.com/opencloud-eu/opencloud)
