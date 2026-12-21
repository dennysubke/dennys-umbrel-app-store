# Warracker on Umbrel

[Warracker](https://github.com/sassanix/Warracker) stores proof of purchase, product photos, manuals and claim records on your Umbrel. This package runs on AMD64 and ARM64 and includes PostgreSQL 15.

## First use

1. Open Warracker from Umbrel over HTTPS on port 53845. Trust your Umbrel's local certificate on devices that will scan QR codes.
2. Select **Create Account**. The first account becomes the owner and administrator. Keep **Require Umbrel login** enabled. To close sign-ups, switch off **Registration Enabled** in **Settings → Site Settings** and save.
3. Set your language, currency, date format and time zone in Warracker. Choose **Add New Warranty → Scan invoice** to read an image or PDF locally. Check the suggested fields, enter the coverage period and save.
4. Open a product to get its QR label. Anyone scanning it still needs access to your Umbrel and the record. Allow camera access when using **Scan QR**, or select an image.

## Scans and reminders

- The scan defaults to English and German. Set `OCR_LANGUAGES` in Umbrel's app settings to change the default. Use `deu` for German only. The scanner reads up to five PDF pages. Keep the entire upload request below 32 MiB.
- In **Settings → Notification Settings**, select a channel, time and time zone. Configure Apprise for push notifications. Only connect services you trust with the notification contents.
- Email reminders and password resets need your own SMTP server. In Umbrel's app settings enter the host, sender, username and a dedicated app password. Use port 587 for STARTTLS or 465 for implicit TLS. The password is visible in those settings. Save the settings before testing email.
- QR labels and email links use Umbrel's local HTTPS hostname and port. Devices need to be able to reach that address. Reprint labels if the hostname changes.

## Storage and recovery

PostgreSQL stores accounts, warranties, claims and settings in `data/postgres`. Uploaded receipts, photos and other documents live in `data/uploads`. Stop the app before a manual file copy and back up both directories together. Retain your Umbrel recovery information. Umbrel derives the two database passwords and session key separately.

Only the Umbrel proxy exposes the application. PostgreSQL uses a private network, and Warracker connects as the owner of its database without PostgreSQL superuser privileges. The web service runs the upstream migrations on startup. Give the first startup time to finish before registering.

For a portable copy of warranty records and local attachments, choose the Backup ZIP option in Warracker's data export. Keep a separate backup of documents stored in an external service such as Paperless-ngx.

[User guide](https://github.com/sassanix/Warracker/wiki/User-Guide) · [Notifications](https://github.com/sassanix/Warracker/wiki/Notifications) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
