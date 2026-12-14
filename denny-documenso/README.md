# Documenso on Umbrel

A workspace for signing PDFs and tracking signatures

## First sign-in

1. Open Documenso from the Umbrel dashboard. Trust the Umbrel local HTTPS certificate on this device. The default address is `https://umbrel.local:8868`. Use the actual hostname shown by Umbrel if it differs.
2. Open **Default credentials** for this app in Umbrel. Use `owner@documenso.invalid` and the generated password. The first launch applies database migrations and creates the local workspace.
3. Change the password in the account security settings. Store it in a password manager. The initial address is reserved for local administration and cannot receive password resets. Umbrel continues to display the original password after a change.

## Sign a PDF locally

Upload a PDF in **Documents**, add recipients and place the fields they should fill in. Choose **Add Myself** to sign your own document. For a manual link, open **Document Settings → General → Document Distribution Method**, select **None** and click **Update**. Under **Notifications** you can also turn off email updates to the document owner. Choose **Send Document → Generate Links**. Each link belongs to one recipient. Treat it as private.

Open the link to sign. Select a signature field, draw, type or upload a signature, and confirm with **Complete**. Open the completed document in the dashboard and choose **Download → Signed**. Download the file directly when working without mail. The standard confirmation screen may mention a copy by email even when no mail server is configured.

## Email and additional accounts

Configure these variables in the app settings on Umbrel. Save the settings and let the app restart.

| Setting | Value |
| --- | --- |
| `NEXT_PRIVATE_SMTP_HOST` | Hostname supplied by your outgoing mail provider |
| `NEXT_PRIVATE_SMTP_PORT` and `NEXT_PRIVATE_SMTP_SECURE` | Typically `587` and `false` for STARTTLS, or `465` and `true` for implicit TLS |
| `NEXT_PRIVATE_SMTP_USERNAME` and `NEXT_PRIVATE_SMTP_PASSWORD` | SMTP username and a dedicated app password |
| `NEXT_PRIVATE_SMTP_FROM_ADDRESS` and `NEXT_PRIVATE_SMTP_FROM_NAME` | Verified sender address and display name |

Use a separate account with a real email address for correspondence. While Umbrel login protects the app, optionally restrict registration with `NEXT_PRIVATE_ALLOWED_SIGNUP_DOMAINS`, set `NEXT_PUBLIC_DISABLE_SIGNUP` to `false` and register at `/signup`. Verify the address and restore the switch to `true`. Each account gets its own workspace. Test with your own mailbox first. Email invitations, verification, notifications and recovery need working SMTP. Mail delivery errors can appear in the logs without SMTP.

## Access for other signers

The default Umbrel login gate also protects recipient links. Never give recipients your Umbrel password. For independent access, first change the initial password, close registration, and arrange a trusted HTTPS endpoint for this app. Set `NEXT_PUBLIC_WEBAPP_URL` to its exact HTTPS origin, including any nonstandard port and no trailing slash. Open Documenso at that same origin for login, cookies and links. Only disable **Require Umbrel login** for this app if you intend to let others reach Documenso directly. It then relies on Documenso authentication and private signing links. Test in a separate browser before sharing real documents.

This package does not create a public address or open a router port. Limit access and outbound connections on the network, especially when enabling webhooks. Review [Documenso's self-hosting guidance](https://docs.documenso.com/docs/self-hosting).

## Signing and backups

The first start creates an encrypted PKCS#12 bundle with a self-signed 3072-bit RSA certificate valid for ten years. It seals completed files for this installation. A reader can confirm document integrity while reporting an untrusted issuer. The local certificate does not establish a signer's identity. It is separate from the HTTPS certificate that protects your connection.

Back up the entire app and keep your Umbrel recovery information private. PostgreSQL holds accounts, PDFs, templates and history in `data/postgres`. The protected key and setup marker live in `data/signing`. The package derives separate database, authentication, encryption and certificate secrets from Umbrel. Restoring just the data folders to a device with different secrets is insufficient. Keep independent copies of completed PDFs. Never publish keys, backups or environment dumps in a support request.

## Package details

- [Documenso 2.23.0](https://github.com/documenso/documenso/releases/tag/v2.23.0) uses separate digest-pinned official [AMD64](https://hub.docker.com/r/documenso/documenso-amd64) and [ARM64](https://hub.docker.com/r/documenso/documenso-arm64) images. Compose selects the matching image from `hooks/images.yml` using the host architecture provided by `exports.sh`. PostgreSQL 17.12 uses a pinned multi-platform image.
- Only the Umbrel proxy joins the shared network. The database is on a private internal network. The app runs without root privileges and uses its own database role. Uploads and local jobs use PostgreSQL. There are no additional Umbrel app dependencies. Telemetry and public registration start disabled.
- The package uses the upstream Prisma migrations and user creation helper. Only the reserved local account is initialized on a fresh instance. Check these interfaces when updating both image digests.
- The installation checks in [GitHub Actions](https://github.com/dennysubke/dennys-umbrel-app-store/actions/workflows/documenso.yml) use disposable umbrelOS hosts. The browser test generates a synthetic document, uses a separate signing session, verifies the downloaded PDF and checks persistence after restart.

[Upstream source and licensing](https://github.com/documenso/documenso/tree/v2.23.0) · [Certificate documentation](https://docs.documenso.com/docs/self-hosting/configuration/signing-certificate/local) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
