# Spotweb on Umbrel

[Spotweb](https://github.com/spotweb/spotweb) builds a searchable index of Spotnet posts from your Usenet provider. You can read comments, follow posts on a watchlist and save NZB files. A separate client such as [NZBGet](../denny-nzbget) or SABnzbd handles downloads.

## First use

1. Install **Spotweb** from Denny’s Community Store and open it through Umbrel over HTTPS. On a standard installation the address is [https://umbrel.local:18955](https://umbrel.local:18955).
2. Sign in to Umbrel, then sign in to Spotweb as **umbrel** with the password in the app’s **Default credentials**. The first start creates the database and owner automatically. Skip the upstream installation wizard.
3. On the empty page, click **Settings**. You can get back here through **Config → Settings**. Select **Newsservers** and enter the hostname, username and password from your Usenet provider. You need access to the Spotnet groups, including `free.pt`. An account is not included.
4. The default connection uses TLS on port 563 with certificate and hostname verification. Check your provider’s settings, then click **Test connection**. If your provider uses STARTTLS, select that mode and the corresponding port.
5. Under **Retrieve**, review the starting date before you save. It defaults to 30 days before installation. Earlier dates can make the first import much larger. This is a fixed starting date, not a rolling deletion policy. Set retention separately if you want to limit storage.
6. Click **Save**. The background service checks for a configured server every 30 seconds. Once configured, it runs Spotweb’s retriever, waits 15 minutes after each run and repeats. Use **Retrieve** in the sidebar for a manual refresh or to see provider errors. A first import can take a while.

## Access and storage

- The Umbrel login protects all routes, including the Newznab API and feeds. A Spotweb API key alone cannot pass that login. Downloading an NZB through the browser works without exposing an endpoint to other apps.
- The owner can change their password in Spotweb. Umbrel continues to show the original password. Use a valid email address in your profile and configure SMTP before relying on email recovery.
- MariaDB stores the index, users, preferences, watchlists and provider settings in `data/mysql`. Spotweb keeps cached images and NZBs in `data/cache`. Stop the app before a manual backup and keep both directories together. Protect backups like credentials and keep your Umbrel recovery material safe. The database passwords derive from it.
- Only the app proxy joins Umbrel’s main network. No service publishes a host port directly. The database uses an internal network. The web server and retriever run unprivileged with read-only root filesystems. Spotweb can contact external servers for provider data, images and community moderation lists. Review these settings before use.

## Package details

The [requested Docker image](https://github.com/jgeusebroek/docker-spotweb) tracks Spotweb’s development branch. This package pins the 20261219 build and MariaDB 11.4.14 by multi-platform digest. It uses Spotweb’s own schema and user services, with a separate background process in place of root cron. The server blocks the web installer. Umbrel refreshes the template files during updates and the containers read the unexpanded sources so PHP and shell variables remain intact.

[Spotweb documentation](https://github.com/spotweb/spotweb/wiki) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [App request #399](https://github.com/dennysubke/dennys-umbrel-app-store/issues/399)
