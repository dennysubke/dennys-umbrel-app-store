# NutriTrace on Umbrel

A food diary for tracking meals, calories and macronutrients

## First use

1. Open NutriTrace from your Umbrel dashboard. Use the HTTPS address shown there, typically `https://umbrel.local:8981`. Trust the local Umbrel certificate on each device so the browser can keep you signed in and install the web app.
2. On **Create Your Account**, choose a username and a unique password. Select **Get Started**. The first account becomes the NutriTrace administrator. There is no preset password.
3. Choose your units and goals. In **Foods**, add an ingredient or look it up. In **Diary**, select the plus sign next to a meal, choose a food and enter the portion. Open **Statistics** to compare days.

Keep **Require Umbrel login** on while setting up. Only grant others access after creating the administrator. Each person needs access to the app in Umbrel and a NutriTrace account for a separate diary. Set up outgoing mail in NutriTrace if you want to send email invitations or password resets.

## Phones and offline access

Open the same address in your phone’s browser. You can add the web app to your home screen. Load it once while connected. The browser keeps a local copy of your diary and syncs changes when the server is available again. Check sync before signing out or clearing site data. Use a private browser profile on shared devices.

The [native Android client](https://github.com/TraceApps/nutritrace/releases/tag/v1.4.0) and direct API clients cannot complete Umbrel’s additional browser login. The web app works with that protection enabled. If you need direct access, first verify that NutriTrace asks for a password in a new browser session. Keep user management enabled. On a trusted network you can then turn off **Require Umbrel login** for this app in Umbrel’s settings. Anyone who can reach the address will see the NutriTrace sign-in page, and upload links will work without signing in. The client must trust the HTTPS certificate. Keep the service off the public internet.

## Privacy and backups

- Manual food and diary entries need no external account. Searches, product images, connected devices and AI requests may contact external services. Review the [upstream privacy notes](https://github.com/TraceApps/nutritrace/blob/v1.4.0/PRIVACY.md) before connecting them. The package supplies no API keys.
- Use **Full Backup** in NutriTrace to save a ZIP with data and images. Download a copy to a separate, secure device. Archives can contain every account’s private data and configuration.
- For a filesystem backup, sync your clients and stop the app. Copy the entire app data folder, including `db`, `uploads` and `backups`. Restore all three together while the app is stopped. Keep the original Umbrel recovery information safe. A different seed changes the session and token encryption keys, so you may have to reconnect integrations.
- Use Umbrel’s storage settings to move the app data. The log level defaults to warnings and errors. Select **info** temporarily in app settings if you need more detail.

## Package details

The official [NutriTrace 1.4.0](https://github.com/TraceApps/nutritrace/releases/tag/v1.4.0) image runs on Linux AMD64 and ARM64. TraceApps publishes the stable build as `latest`. Compose pins the multi-platform digest for [this source revision](https://github.com/TraceApps/nutritrace/tree/888c9664cd3a0222a9449cff506264097a2ae9b2). The app runs as UID and GID 1000 with a read-only root filesystem. Only the Umbrel gateway provides access to the service on port 3001. Session signing and integration token encryption use separate keys derived by Umbrel.

[User guide](https://traceapps.github.io/docs/nutritrace/) · [AGPL-3.0 license](https://github.com/TraceApps/nutritrace/blob/v1.4.0/LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-nutritrace) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
