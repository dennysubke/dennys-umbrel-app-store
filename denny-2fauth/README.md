# 2FAuth on Umbrel

A self-hosted authenticator for one-time codes in your browser

[2FAuth](https://2fauth.app/) generates TOTP, HOTP and Steam Guard codes. This package runs the [upstream 10.0.0 image](https://hub.docker.com/r/2fauth/2fauth/tags?name=10.0.0) on Linux AMD64 and ARM64. It has its own data directory and app seed. Installing the community package alongside the official Umbrel package creates a separate instance.

## First use

1. Open **2FAuth** from the Umbrel dashboard. Use the same HTTPS hostname every time, especially with passkeys. The default address is [https://umbrel.local:8496](https://umbrel.local:8496). For camera and passkey access, trust your own Umbrel certificate on the client device using **Settings → Advanced settings** in umbrelOS.
2. Select **Register** immediately. The first user becomes the administrator. Choose a unique password with uppercase and lowercase letters, a number and a symbol. There is no shared default password.
3. For a private installation, open **Admin panel → Authentication** and enable **Disable registration**. Keep **Require Umbrel login** on. Until you close registration, anyone who can open the app can create another user.
4. Choose **New** to scan a QR code or upload an image. You can also use the advanced form or [import existing accounts](https://docs.2fauth.app/usage/migration/). Check a code with the original service before removing an old authenticator. Store that service's recovery codes separately.

**Keep a separate way to sign in to Umbrel.** If the dashboard requires a two-factor code, keep a copy of that account on another device. You need access to the dashboard to open this app.

## Email and additional users

This package starts in private mode behind Umbrel login. The mailer discards messages in memory and email verification is off. Password reset and email change links cannot be delivered with these defaults.

Before allowing additional users, configure SMTP in the app's Umbrel settings. Set the server, port, username, password and authorized sender, then select `smtp`. The app requires TLS and checks the server certificate. Send a test message from 2FAuth and confirm delivery. Then set `ENFORCE_EMAIL_VERIFICATION` to `true`. Unverified local users, including the administrator, will need access to their registered inbox. Review [the v10 verification rules](https://docs.2fauth.app/getting-started/upgrade/upgrading-to-v10/).

## Privacy and recovery

- A one-time Laravel migration calls 2FAuth's settings service on a fresh, empty installation. It enables **Protect sensitive data** and **Enforce strong passwords**, and disables the automatic GitHub release check. Changing these settings later is supported. A restart preserves the administrator's choices.
- Automatic service icon lookup is off for new users. Manually fetching icons or enabling the option can send service names to external icon providers.
- The web interface and API both require Umbrel login by default. A browser extension or external API client that only sends a 2FAuth token cannot pass this additional login.
- The image stores SQLite, icons, OAuth keys and application storage under `data/app`, mounted at `/2fauth`. Encrypted account fields depend on the app-specific key that Umbrel supplies through `APP_SEED`. A copy of the database alone is insufficient.
- Back up the full installation and safeguard your Umbrel recovery material. For migration to a different Umbrel, use a protected 2FAuth export while you still have access. Exports can contain the secrets needed to generate codes. Encrypt them separately and keep them off the device. Never post exports, QR codes or keys in a support request.

## Package details

The proxy listens on port 8496 and reaches the upstream service on port 8000. Only the proxy and 2FAuth share the dedicated Docker network. Outbound connections remain available for configured mail and optional lookups. The app runs as UID and GID 1000 with all Linux capabilities dropped, privilege escalation disabled and no host port mapping. The health check uses the upstream `/up` route.

[Upstream source](https://github.com/Bubka/2FAuth/tree/v10.0.0) · [Release notes](https://github.com/Bubka/2FAuth/releases/tag/v10.0.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
