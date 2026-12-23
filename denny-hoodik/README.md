# Hoodik on Umbrel

[Hoodik](https://hoodik.io) stores files and Markdown notes on your Umbrel. Your browser encrypts uploads and opens the files you download. You can search your library, restore earlier versions and give other Hoodik users read or edit access.

## First launch

1. Keep **Require Umbrel login** on. Open Hoodik from the Umbrel dashboard over HTTPS on port **28414**. The usual address is `https://umbrel.local:28414`. Use the name shown by your Umbrel if it differs. Follow Umbrel's instructions to trust its local certificate on each device.
2. Select **Create an Account** and enter your email address and a unique password. The first registered user becomes the administrator. No mail server or default password is required.
3. **Save the recovery key outside Hoodik** before continuing. Keep a second copy somewhere safe. If you lose both your password and recovery key, the server cannot recover the contents of your drive. Set up two-factor authentication and store its backup separately.
4. Open **Settings**, clear **Allow public registration** and select **Save Settings**. This still allows invitations and addresses matched by your whitelist. Review that list before opening access to anyone else.

## Share a file

Open the menu next to a file or folder and choose **Sharing**. In **People**, find a registered user by email, check the fingerprint with them and assign the least access they need. The **Public link** tab on a file lets you create or revoke a link. Anyone who can reach the server and has the full link, including the part after `#`, can open it. Treat the whole URL like a password.

The default Umbrel login also covers links and API requests. A recipient needs access to Umbrel, and native clients cannot pass that browser login. Keep your Umbrel password private.

For guests or mobile clients, first finish the administrator setup, close registration and enable two-factor authentication. Use a dedicated HTTPS address reachable by the intended devices, such as a private network address with a trusted certificate. For a reverse proxy, route only Hoodik to the HTTPS app port and preserve the original host and authorization headers. Set **APP_URL** to the full external origin in the Umbrel app settings, then open Hoodik at that address to generate links. Leave **APP_URL** unset for automatic LAN addressing.

Only when you are ready, turn off **Require Umbrel login** for Hoodik. This exposes the entire app to anyone who can reach that address. Hoodik still requires its own login for private data. Check a test link in a private window, then revoke it. If uploads hit a proxy body size limit, set **TAR_TRANSFER_DISABLED** to **true** to use smaller requests.

## Optional email

Email is off on first launch. Accounts activate immediately. To send invitations or verification mail, enter **SMTP_ADDRESS**, **SMTP_PORT**, **SMTP_DEFAULT_FROM_EMAIL** and the sender name. Use port **587** for STARTTLS or **465** for implicit TLS. Enter both **SMTP_USERNAME** and **SMTP_PASSWORD** if the relay requires authentication. Store a dedicated app password here because people with access to Umbrel app settings can see it. Select **smtp** for **MAILER_TYPE**, save and send a test email under Hoodik **Settings** before requiring verification.

## Storage and recovery

The persistent `data/hoodik` directory contains encrypted file chunks, `sqlite.db`, user accounts, version history and `settings.json`. Back up the entire directory together. For a manual copy, stop the app first. Restore it while stopped with ownership preserved for UID and GID 1000. Start the app, sign in and open a known file. Each user needs their own credentials or recovery key independently of this backup.

## Package details

The [upstream image](https://hub.docker.com/r/hudik/hoodik/tags?name=v2.6.5) is pinned to the multi-platform digest for Linux AMD64 and ARM64. It runs without root privileges or Linux capabilities. The root filesystem is read-only. Only the app proxy joins both the Umbrel network and Hoodik's private bridge. Umbrel terminates HTTPS and forwards requests internally to port 5443. The health check tests access to SQLite and file storage.

Umbrel supplies a stable per-app signing secret. Hoodik uses its built-in header authentication mode so other apps on the same host do not receive Hoodik cookies. This stores tokens in browser storage accessible to scripts on the Hoodik origin. Use a trusted browser and sign out on shared devices.

## Credits and support

Hoodik by [Tibor Hudik](https://github.com/htunlogic) is available under [CC BY-NC 4.0](LICENSE.md) for non-commercial use. Contact [the developer](mailto:hello@hudik.eu) for commercial licensing. The [original icon](https://github.com/hudikhq/hoodik/blob/v2.6.5/web/public/android-icon-512x512.png) by [Nikola Matošević](https://yourdeardesigner.com/) was resized to 256 × 256. The gallery shows Hoodik 2.6.5 with sample data, captions and a decorative background. This independent package uses the unmodified upstream software.

Report [package issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues) or [Hoodik issues](https://github.com/hudikhq/hoodik/issues) without passwords, recovery keys or share URLs.
