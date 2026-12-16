# Wishlist on Umbrel

[Wishlist](https://github.com/cmintey/wishlist) by Carter Mintey lets families and friends choose gifts together while keeping claims hidden from the recipient by default. This package runs the [upstream v0.70.0 image](https://github.com/cmintey/wishlist/pkgs/container/wishlist) on AMD64 and ARM64. No other Umbrel app is required.

## First sign-in

1. Open Wishlist from umbrelOS 2.0 or later. Use the HTTPS address shown by Umbrel, usually `https://umbrel.local:3280`. Trust the Umbrel local certificate on each device.
2. Sign in as `admin` with the initial password under **Default credentials** in Umbrel. Change your display name, the placeholder address `admin@wishlist.invalid` and your password in your account. Umbrel continues to show the original password after a change.
3. Invite people from your group so they join the right list collection. Copy the invitation link to send it yourself. Invitations expire after 72 hours. Configure SMTP in Wishlist only if you want it to send email.
4. Add a wish by entering the details yourself or pasting a product URL. Members can claim a gift and mark it as purchased. Use separate groups for different circles of friends.

## Access and sharing

Wishlist handles sign-in so family members never need your Umbrel credentials. Registration requires an invitation. The package uses the application's own signup form on loopback to create the first administrator before the proxy starts. It skips existing users and never resets an account on restart.

Local links require access to your network and a trusted Umbrel certificate. Anyone who can reach a public registry and has its link can view it and claim gifts. Treat public links and direct image URLs as shareable. Product lookups connect to the shops and image hosts you select.

Under **Settings** in Umbrel, change `DEFAULT_CURRENCY` to set the currency for new items. Only override `ORIGIN` if you have already configured a separate HTTPS reverse proxy. Use its full origin, including a nonstandard port if needed, without a path or trailing slash. Open Wishlist through that address so form submissions, secure cookies and invitation links work. Clear the override to return to the local address. Changing this setting does not configure remote access.

## Storage and updates

The package keeps SQLite and its initialization marker under `data/db/` and uploaded pictures under `data/uploads/`. Use Umbrel backups or stop the app before copying both directories together. Protect backups as they may contain email settings and active sessions.

The container runs as UID and GID 1000 with a read-only root filesystem. Each start applies the bundled Prisma migrations, seed and data patches before launching Caddy and the web server. The app has no direct host port bindings. No Docker socket or shared folders are mounted.
