# Flarum on Umbrel

A community forum for questions, ideas and ongoing discussions

Install **Flarum** from Denny’s Community Store and open it from your dashboard. The first start creates the database and prepares the forum. Log in as **admin** with the password shown under **App settings → Default credentials**. Flarum has its own accounts and permissions for visitors and members.

## Set up the forum

In **Administration**, set the forum title, create tags and choose who can join, read or post. Configure your SMTP server and sender under **Mail** and send a test message. Replace `admin@flarum.invalid` with your own address in the administrator account. Flarum uses email for confirmations, notifications and password resets.

## Address and storage

The dashboard opens the local HTTPS address on port **4895**. To use your own domain, route it to this app, preserve the original host and HTTPS scheme in your reverse proxy and set `FLARUM_BASE_URL` to the full origin in **App settings → Advanced settings**. For example, use `https://forum.example.org` with no trailing slash. Open that address after saving. Flarum uses one canonical origin for links, assets and sign-in.

Accounts, discussions and settings live in `data/mysql`. The `data/forum` directory holds avatars, logos, storage and the list of additional extensions. Stop the app before copying these directories for a consistent backup. Restore both together with the same Umbrel app secrets. The bundled scheduler runs Flarum’s scheduled jobs once a minute.
