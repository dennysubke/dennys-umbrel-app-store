# InvoiceShelf on Umbrel

[InvoiceShelf 2.4.9](https://github.com/InvoiceShelf/InvoiceShelf/releases/tag/2.4.9) manages customers, estimates, invoices, payments and expenses. This package runs on AMD64 and ARM64 devices with umbrelOS 2.0 or later. It uses SQLite and the built-in PDF renderer. No other Umbrel app is required.

## Set up your company

1. Open **InvoiceShelf** from Umbrel over HTTPS on port **18285**. Use the LAN hostname shown by Umbrel and trust the Umbrel certificate on your device.
2. Select your language and continue through the server and permissions checks. Keep the suggested app URL, **sqlite** connection and database path at `/var/www/html/storage/app/database.sqlite`. Leave the overwrite option off.
3. Confirm the prefilled domain including the port, for example `umbrel.local:18285`. The domain field omits the HTTPS prefix.
4. Configure your outgoing mail provider, or choose **mail**, enter your sender name and email address, and finish setup without sending messages. Set up and test SMTP under **Settings** before relying on email delivery or password resets.
5. Create your administrator account and enter your company details. Save your password in a password manager. Check the currency, time zone and financial year carefully. The initial currency may differ from your local currency and cannot be changed after you record transactions.

## Working with customers

Convert an estimate into an invoice, record partial payments and download a PDF from the invoice view. The built-in scheduler checks recurring invoices every minute and updates overdue invoices and expired estimates daily while the app runs.

Umbrel sign-in protects the setup wizard, the app, the API and customer links. People outside your Umbrel cannot open those links. Send customers the downloaded PDFs directly. Keep your Umbrel credentials private.

## Backups and updates

Stop InvoiceShelf before copying the complete app data directory. Keep hidden files, restrict access to the backup and test restoration before relying on it. Restore the entire directory while the app is stopped and preserve ownership by UID and GID 82.

| Location | Contents |
| --- | --- |
| `data/storage/app/database.sqlite` | Accounts, company settings, invoices and payment history |
| `data/storage/app/.app_key` | Per-installation encryption key required to restore the database |
| `data/storage/` | Uploaded files, templates, local media and other application state |
| `data/modules/` | Installed modules |

Use Umbrel to update the pinned [official image](https://github.com/InvoiceShelf/docker). The installation wizard initializes the database. A short-lived container without network access sets the owner and permissions on the two mount points before each start. The web service runs as the image's unprivileged user on a separate network behind the HTTPS proxy. Its startup hook supplies the LAN origin to PHP and limits host-wide header changes. In 2.4.9 it also uses the PDF driver's raw output in the shared document response so a nested HTTP header cannot precede the PDF file.

[InvoiceShelf documentation](https://invoiceshelf.com/docs/v2/installation) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
