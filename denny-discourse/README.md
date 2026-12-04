# Discourse on Umbrel

A community forum for conversations that stay easy to find

Install **Discourse** from Denny’s Community Store and open it from the dashboard. On first start Discourse migrates the database and compiles the forum assets. Allow several minutes. Sign in as **forumadmin** using the password shown under **App settings → Default credentials**. The Discourse setup wizard lets you name your community and choose its language and theme.

### Email and invitations

In **Umbrel → App settings → Discourse → Advanced settings**, set `UMBREL_ADMIN_EMAIL` to your own mailbox. Umbrel can replace the initial placeholder address once. Future address changes are managed in your Discourse profile. The administrator can sign in locally before setting up email.

Enter your SMTP server, port, username, password and authorized sender address. Port 587 uses STARTTLS. For port 465 enable `DISCOURSE_SMTP_FORCE_TLS`. Save the settings and send a test message from **Discourse Admin → Email**. You can now invite members and receive password reset messages. To open registration, turn off **invite only** in the Discourse admin settings.

### Public domain

The dashboard uses Umbrel’s local HTTPS address on port **4587**. To publish the forum, point your reverse proxy at the app, enable HTTPS on the public domain, preserve the original Host header and forward the HTTPS scheme. In the app settings, set `DISCOURSE_HOSTNAME` to your public hostname and `DISCOURSE_PORT` to its external port, normally **443**. Discourse uses this address for canonical links and email.

### Storage and updates

PostgreSQL stores posts and accounts, Redis persists the background job queue, and the shared directory holds uploads and forum backups. All three live under the app’s `data` directory. In Discourse Admin → Backups, enable uploads in backups if you want to move a forum together with its attachments. Download a backup before updating or migrating.

This package pins the Discourse extended-support release and multi-architecture images by digest. Apply package updates from Umbrel. Upstream describes its prebuilt Compose image as experimental. [Discourse image notes](https://hub.docker.com/r/discourse/discourse)
