# VoucherVault for Umbrel

Keep gift cards, coupons, vouchers and loyalty cards on your Umbrel. Open a card on your phone to show its barcode or QR code at checkout. For gift cards, enter purchases as negative amounts and top-ups as positive amounts. VoucherVault uses those entries to calculate the remaining balance.

## First sign-in

1. Open VoucherVault from your Umbrel home screen. On a device named Umbrel the usual address is `https://umbrel.local:28384/`. Use the device’s local hostname and trust its HTTPS certificate on each device.
2. Keep **Require Umbrel login** enabled. Then sign in to VoucherVault as **admin** with the app password in Umbrel’s **Default credentials**.
3. Choose **Change Password** from the account menu. Umbrel continues to show the original password. A restart preserves your new one.
4. Choose **Create New Item**. Pick a type, enter the issuer and value, then scan the code, import it from an image or type it in. You can also attach one JPEG, PNG or PDF up to 5 MB.

Use the **Admin Panel** to add individual accounts. Administrators can see every user’s data. To share a card, open it and select **Share**. Recipients need access through Umbrel and a VoucherVault account. Keep the Umbrel login in mind when configuring an external API client.

## Reminders and offline access

Open **Notification Settings** and add a trusted [Apprise destination](https://github.com/l4rm4nd/VoucherVault/wiki/03-%E2%80%90-Notifications). Apprise support is built in. The daily task sends the item type, name, expiry date, value and currency to that destination. No destination is configured initially.

| Umbrel app setting | Default | Purpose |
| --- | --- | --- |
| `EXPIRY_THRESHOLD_DAYS` | 30 | First reminder and the Expiring Soon filter |
| `EXPIRY_LAST_NOTIFICATION_DAYS` | 7 | Final reminder for unused cards |

Select **Cache for Offline** before leaving home to keep a local copy for up to 48 hours. Only cache cards on a device you control. Choose **Purge Cache** when you no longer need them. Merchant logos and optional currency conversion can contact external providers.

## Storage and recovery

Back up the entire `data/database` directory with the app stopped. It contains the SQLite database and uploaded files, including redeemable codes and any notification URLs you saved. Protect the backup and restore the whole directory together before starting the app. Redis is a private job queue and needs no backup.

The initial setup runs without a network. It takes ownership of the database directory, drops to UID and GID 33 and initializes an empty installation before the upstream server starts. An existing database bypasses account creation. The web service runs as UID 33. Only the Umbrel proxy joins the shared network.

## Project

[VoucherVault 1.32.2](https://github.com/l4rm4nd/VoucherVault/tree/v1.32.2) by LRVT and contributors. The icon and gallery use the [project logo](https://github.com/l4rm4nd/VoucherVault/blob/v1.32.2/myapp/static/assets/img/logo.png) and [example screenshots](https://github.com/l4rm4nd/VoucherVault/tree/v1.32.2/screenshots) with a new background, browser frame and captions. See the [upstream license](LICENSE.vouchervault).

[Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues) or [contact the upstream project](https://github.com/l4rm4nd/VoucherVault/issues).
