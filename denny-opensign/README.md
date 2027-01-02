# OpenSign on Umbrel

Open the app from the Umbrel dashboard using its HTTPS LAN name. Trust your Umbrel's local certificate authority on the device first. Create the administrator account when prompted. Use **Sign yourself** to upload a PDF, place the signature and date, fill in both fields and choose **Finish**. Download the signed copy and the separate certificate from the completed document.

## Access and email

Keep **Require Umbrel login** enabled. This package is designed for a private installation. A link can only be used by a recipient who can reach the same Umbrel hostname and pass its access controls. Never share Umbrel credentials. Neither an Internet-facing endpoint nor an outbound email account is provisioned.

Signing your own files works without email. To enable invitation and password reset emails, stop the app and create a private plain-text file named `data/identity/smtp.env` under the OpenSign app data directory. On a standard installation this is `~/umbrel/app-data/denny-opensign/data/identity/smtp.env`. Use the following format with your provider's values.

```dotenv
SMTP_ENABLE=true
SMTP_HOST=smtp.example.org
SMTP_PORT=465
SMTP_USERNAME=sender@example.org
SMTP_USER_EMAIL=sender@example.org
SMTP_PASS="replace with the provider's app password"
```

Set permissions to 0600 and ownership to the app user (UID 1000). Start OpenSign again. The server verifies the connection at startup. Port 465 uses implicit TLS. Test with a non-sensitive document before relying on delivery. Email recipients and the mail provider may receive copies of your documents. Store the file only on your Umbrel. Do not commit credentials to Git.

## Storage and recovery

- `data/db` and `data/configdb` hold MongoDB data. The application uses a database-specific account on a private network.
- `data/files` holds the local file store. OpenSign uses absolute URLs. Keep the same HTTPS hostname and port when restoring.
- `data/identity` contains a unique self-signed PKCS#12 certificate, its passphrase and any optional SMTP settings. Protect this directory as a private key. The passphrase lives alongside the key. PDF readers may report an unknown issuer. The completion certificate records the signing process.
- Stop the app before a manual backup. Save all of `data` together in an encrypted backup. Keep the Umbrel recovery words separately. MongoDB credentials and the Parse master key depend on that Umbrel seed. Restoring to a different seed or changing the hostname requires a separate migration.

## Package details

The [OpenSign 3.3.4 source](https://github.com/OpenSignLabs/OpenSign/tree/b4b4e4cc297057502e40bb9ea25b0bba841869e7) matches the upstream image revisions. The two official main images are pinned by digest. The client startup script uses the bundled PDF.js worker, points the PDF font at the server's identical copy and corrects the stale footer label from the release build. The browser still requests Bootstrap styles from jsDelivr and icon fonts from OpenSign. The package does not publish direct host ports. The access proxy can appear as the network address in the audit trail.

MongoDB 8 requires an [AVX-capable x86-64 or ARMv8.2-A processor](https://www.mongodb.com/docs/manual/administration/production-notes/). A Raspberry Pi 4 lacks the required ARM instruction set.

See the [upstream license and component exceptions](https://github.com/OpenSignLabs/OpenSign/blob/v3.3.4/LICENSE) and the [Umbrel integration source](https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-opensign).
