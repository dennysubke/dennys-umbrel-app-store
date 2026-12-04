# Anchor on Umbrel

A notebook that syncs your notes across devices

Install Anchor from Denny’s Community Store and open it from your dashboard. Choose **Create an account** to register the first administrator. Under **Admin → Sign-in**, you can close registration or require approval for new users.

## Connect a phone

Enter the full server address shown when you open Anchor, including `https://` and port `8850`. Use the same Anchor account on each device. For local HTTPS, trust your Umbrel’s local certificate authority on the device. The mobile app keeps a local database and syncs when it can reach the server again. In the web editor, keep the tab open if you lose the connection until it shows that your edits have been saved.

## Data and backups

The app’s data folder contains the embedded PostgreSQL database, uploads and Anchor’s signing key. **Settings → Import and export** lets each user download an Anchor ZIP with their notes, tags and attachments or export notes as Markdown.

If you use OpenID Connect with a custom domain, set **APP_URL** to that domain’s HTTPS origin in Umbrel’s app settings. Configure the provider in **Admin → Sign-in** and register `/api/auth/oidc/callback` on that origin as the web callback.

[Anchor](https://github.com/ZhFahim/anchor) · [Release notes](https://github.com/ZhFahim/anchor/releases/tag/v0.18.1)
