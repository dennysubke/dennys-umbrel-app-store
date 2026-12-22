# GiftManager on Umbrel

[GiftManager 2.10.1](https://github.com/icbestCA/giftmanager/releases/tag/v2.10.1) lets families and friends keep wish lists, coordinate purchases and draw names for Secret Santa. The package uses the [official image](https://hub.docker.com/r/icbest/giftmanager/tags) for AMD64 and ARM64. It needs no separate database or email account.

## First use

1. Install GiftManager from Denny’s Umbrel App Store. Open it from the Umbrel home screen over HTTPS on port 28406. Use the hostname of your Umbrel and trust its local certificate on each device.
2. Keep **Require Umbrel login** on while you create your administrator account. Enter a username, password, display name and birthday. Email is optional. Sign in with the account you just created.
3. Open the menu and choose **Admin Dashboard → Add User**. Create a separate account for each person. Use **Families** to group them. Open registration is off by default.
4. For direct access from a trusted network, you can now disable **Require Umbrel login** in the Umbrel settings for GiftManager. Each person can then sign in with their own GiftManager credentials. Keep your Umbrel password private. Restore the Umbrel login requirement before resetting account data.

A guest or shared link also needs network access to this Umbrel. With the Umbrel login requirement enabled, the link will first prompt for Umbrel authentication. Treat a public link as private and revoke it when the occasion is over. Keep the service on a trusted network or VPN.

## Gifts and exchanges

Open **Add ideas** to save an item, its price and a link. Use **Advanced** to change the currency or switch between English and French. On someone else’s list, the **Purchase** button records a purchase. It does not place an order. The arrow lets you hide your name from other shoppers. The cart shows your purchases.

In **Admin Dashboard → Secret Santa**, choose the participants and optional exclusions. Draw names automatically or set the pairs manually. Participants can check their own assignments from the dashboard. Store the downloaded pairing file privately if you want to avoid repeat pairings next year.

## Optional email

GiftManager works without mail. For notifications, open the app settings in Umbrel and select a provider.

- For **smtp**, supply the relay host and any required credentials. The package uses STARTTLS on port 587 or implicit TLS (`ssl`) on port 465. Set the port explicitly if your provider uses a different one.
- For **mailjet**, set the API key and secret. Without credentials, this default sends no mail.

Save the settings. In GiftManager, open **Admin Dashboard → Email Settings**, save an authorized sender address and send a test message. Use dedicated credentials and protect access to app settings and backups. The browser requests some scripts, styles and the favicon from external hosts. Optional image previews can contact product sites.

## Storage and runtime

Back up the entire `data/giftmanager` directory and the app settings. Stop the app before a manual file copy. The directory maps to `/app/data` and contains the JSON records for accounts, lists, purchases, assignments and settings, plus avatars. Umbrel can move the data directory to another drive.

Umbrel supplies a stable per-install signing key. Gunicorn processes requests sequentially so two buyers cannot write the JSON files at the same time. The service runs as UID and GID 1000 with a read-only root filesystem and no published container port. Umbrel routes requests to port 5000 on a dedicated network.

[Upstream guide](https://gift.icbest.ca/) · [Source and MIT license](https://github.com/icbestCA/giftmanager/tree/v2.10.1) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
