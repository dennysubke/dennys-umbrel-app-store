# Guestroll on Umbrel

[Guestroll](https://achedon12.github.io/guestroll/) collects photos from guests at weddings, birthdays and other events. The package uses the upstream 1.0.1 image for Linux AMD64 and ARM64. One container stores the albums and SQLite database on your Umbrel.

## Host an event

1. Set up trust for your Umbrel’s local HTTPS certificate. Open Guestroll from the dashboard, usually at `https://umbrel.local:18482/admin`.
2. Type `admin` into the email field and paste the password from Guestroll’s app settings in Umbrel. Umbrel manages this password. If you add an email address to the owner account, use it to sign in. You can enable two-factor authentication in Guestroll.
3. Choose **New event**. Select the camera, file picker or both. Set an access code if a forwarded link should be insufficient to join. Use approval before publication to review photos for a live wall.
4. Open **QR & sharing**. Scan the code from a second device on the network your guests will use. Check that you can take a picture and see it in the host album before printing the cards.
5. Close uploads after the party. Download a ZIP of the album or share a separate gallery link with a password and an expiry date.

## Guest access

The Umbrel dashboard login is disabled for this app so guests can use their phones without an Umbrel account. Guestroll protects its own admin pages and API with a separate login. Keep that password private. Anyone with a valid event link and any required code can upload while the event is open. The browser asks for camera permission.

On your LAN, phones need to reach your Umbrel by name and trust its local certificate. Isolated guest Wi-Fi can block access. For a venue outside the LAN, arrange a reachable HTTPS address with a trusted certificate. Forward the complete site, preserving the original host including any port and the HTTPS scheme. Allow uploads large enough for your events. Follow the [deployment guide](https://github.com/achedon12/guestroll/blob/v1.0.1/docs/deployment.md).

In Umbrel’s advanced app settings, set `PUBLIC_URL` to that origin, for example `https://photos.example.org`. This changes links and QR codes. It does not configure DNS, a certificate or a tunnel. If the address changes, print fresh cards. Set `TZ` to the venue’s time zone, for example `Europe/Berlin`, before scheduling uploads.

## Storage and updates

Umbrel serves HTTPS on TCP 18482. Only the app proxy is connected to both networks. Guestroll runs as UID and GID 1000 with a read-only root filesystem and no published container port. The package disables anonymous statistics and upstream update checks. Install updates through Umbrel.

Monitor free space, especially if you enable video. Use Guestroll’s **Settings → Data** backup or stop the app and copy the complete `data/guestroll` directory, including `.session-secret`, the database and all uploads. Keep the backup private. An album ZIP contains media and cannot restore accounts or settings.

[Guestroll documentation](https://achedon12.github.io/guestroll/getting-started) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
