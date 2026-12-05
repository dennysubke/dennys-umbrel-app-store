# Joplin Sync Server

An open-source synchronization server for Joplin

## Installation and updates

Install Joplin Sync Server on 64-bit Raspberry Pi (ARM64) or x86-64 Umbrel devices. If Joplin is already installed, choose **Update** in the App Store. The update reuses the PostgreSQL database in `data/joplin/postgres`, including your accounts, notes and attachments.

## Connecting a Joplin client

Open the app using your Umbrel's local hostname on port 22300, for example `http://umbrel.local:22300`. Sign in with the credentials shown by Umbrel on a new installation, change the initial admin password and create a regular user for sync. Existing installations use their current Joplin credentials.

In Joplin's **Synchronisation** settings, select **Joplin Server**, enter the server address and the regular user's credentials, then choose **Check synchronisation configuration**. Desktop and mobile clients need direct access to Joplin's login. On umbrelOS 2, once you have secured the admin account, you can turn off Umbrel authentication for this app in its settings.

For a reverse proxy or HTTPS tunnel, set `APP_BASE_URL` in the app settings to the full external address, for example `https://notes.example.com`. Preserve the original Host header at the proxy and use that same address in all clients.
