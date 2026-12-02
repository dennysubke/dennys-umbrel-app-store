# OpenCloud on Umbrel

Install OpenCloud from Denny's Umbrel App Store on umbrelOS 2 or later. Trust the local HTTPS certificate from your Umbrel's settings on each client device. Open the app from the dashboard and sign in as `admin` with the password shown by Umbrel.

OpenCloud uses a fixed HTTPS address for sign-in and sync, for example `https://umbrel.local:8845`. The app redirects requests made by IP address or over HTTP to that address. Use the address in your browser after the redirect when connecting a desktop or mobile client. Your device and anyone opening a share link must be able to reach that hostname on the local network.

Files, accounts and settings are stored under the app's `data/` directory. Back up `config/` and `storage/` together. The default POSIX storage driver requires a filesystem with extended attributes. Online office editing requires a separate office integration.

[OpenCloud documentation](https://docs.opencloud.eu/) · [OpenCloud on GitHub](https://github.com/opencloud-eu/opencloud)
