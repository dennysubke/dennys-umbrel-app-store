# Surmai on Umbrel

[Surmai](https://surmai.app/) brings the bookings, documents, itinerary and expenses for a trip together. The official image includes PocketBase, so you can get started without a separate database or API key.

## First trip

1. Open Surmai from the Umbrel dashboard. The usual address is https://umbrel.local:28423. Install and trust the Umbrel HTTPS certificate on each device you will take with you.
2. Keep **Require Umbrel login** enabled. In Surmai, use `admin@surmai.local` and the app password shown by Umbrel. This address is a local sign-in name and cannot receive email.
3. In **Settings → Datasets**, load World Places for destination search and time zones. Add airports and airlines for flight lookups. The app includes all three datasets. The places import can take a few minutes.
4. Choose **New Trip**, select your dates and add a destination. Add transport, lodging or activities, attach booking confirmations and set a budget. Open **Itinerary** to see events in order.
5. On each trusted device, open the trip while connected. Wait for **Available offline** and check your essential documents in airplane mode before departure. Keep a separate copy of critical travel documents. Reconnect and let edits sync before signing out or clearing browser data.

## Accounts and sharing

The initial migration creates a PocketBase administrator and a Surmai user with the same email address and password. Umbrel shows the original credentials. A restart does not reset them. If you change credentials, keep the email addresses in sync and update both passwords. Changing only the user profile does not rotate the PocketBase administrator password.

Review new account registration in **Settings** and keep it closed if you only want invited travelers. Use **Settings → Users** to invite someone and share a trip with their own Surmai account. A Surmai invitation does not grant access through Umbrel. Never share the administrator password. For outgoing mail and absolute links, configure SMTP and set the application URL in [PocketBase](https://surmai.app/documentation/configuration/using-pocketbase-admin-portal) at `/_/` to the actual HTTPS address, including the port.

Surmai can contact external providers for exchange rates, map tiles and flight searches. Email import can send booking details to the model you choose. Leave optional integrations disabled unless you trust the provider with that information. The Umbrel proxy also protects the API, PocketBase console and file downloads. External clients that cannot pass this login will not work directly.

## Storage and recovery

Surmai is in alpha. Before updates, stop Surmai and copy the entire `data/pb_data` directory to a separate, protected location. It contains the database, user accounts, settings and uploaded files. A single trip export is useful for sharing or moving a trip but does not back up the whole instance.

To restore, stop Surmai, preserve the current directory and restore the saved directory with its original ownership. Start the same app version and check an itinerary and its attachments. Use the credentials from the restored database. Keep your Umbrel recovery information separately.

## Package details

The [upstream 0.6.6 image](https://github.com/rohitkumbhar/surmai/releases/tag/v0.6.6) is pinned to its multi-platform digest for AMD64 and ARM64. The server runs as UID and GID 1000 with a read-only root filesystem. Only the Umbrel proxy can reach the web service on its private Docker network. Temporary exports use memory-backed storage and disappear when the container stops. This package uses local storage and does not enable Litestream replication.

The [original fish icon](https://github.com/rohitkumbhar/surmai/blob/v0.6.6/public/icons/logo.svg) comes from Surmai. See the [MIT license](LICENSE) and [setup guide](https://surmai.app/documentation/installation).
