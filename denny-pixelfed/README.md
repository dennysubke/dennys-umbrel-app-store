# Pixelfed on Umbrel

A self-hosted photo community for sharing albums across the fediverse

Install Pixelfed from Denny’s Community Store and open it from the dashboard. The first start creates the database, imports the location directory and generates the instance and OAuth keys. Sign in with **admin@pixelfed.invalid** and the password under **App settings → Default credentials**. The account’s public username is **photoadmin**. Changing its password in Pixelfed takes effect across restarts.

### Using Pixelfed at home

The dashboard opens Pixelfed over your Umbrel’s local HTTPS hostname on port **4588**. Add the Umbrel local certificate to your devices if prompted. You can publish photos and albums immediately. Registrations start closed. Other people with access to this address can see public posts. Use the audience control on the composer for private posts.

### Joining the fediverse

1. Choose the domain you want in account handles, such as `photos.example.org`. Set it before sharing posts or following remote accounts. Other servers store identifiers based on this address.
2. Configure DNS and a reverse proxy or tunnel. Serve the public domain over HTTPS on port 443. Forward requests to the Umbrel app port **4588**, preserving the original `Host` and HTTPS scheme. Forward `/.well-known/webfinger` and ActivityPub paths along with the web interface.
3. Set **PIXELFED_PUBLIC_DOMAIN** to the hostname in **App settings → Advanced settings** and save. Pixelfed now uses that address for links, media and federation. Opening the dashboard shortcut redirects to the public domain, so it must also resolve on your LAN.

### Email and new accounts

Enter your SMTP host, port, username, password and authorized sender address in **Advanced settings**. Save, then change the placeholder address in the Pixelfed administrator profile to your own inbox. For a community that accepts new members, configure registration in the Pixelfed administration panel and test the verification email. Mail also enables password recovery.

### Backups

Back up the entire app using Umbrel. MariaDB holds accounts, posts and their relationships. The storage directory contains the original media, thumbnails and OAuth keys. Redis persists the queues for background jobs. Restore the app together with the original Umbrel secrets and domain to preserve sessions and the instance identity.

The official Docker image omits the stock public media. The package includes Pixelfed’s seven original avatar, header, emoji and thumbnail fallback images in `public-media.b64.template`. Umbrel renders this base64-encoded tar archive on installation and updates. Only missing files are installed. [Pixelfed 0.15.2 media sources](https://github.com/pixelfed/pixelfed/tree/b19607f1315b45aead25bc827c5e691a62317894/storage/app/public) · [Upstream license](https://github.com/pixelfed/pixelfed/blob/b19607f1315b45aead25bc827c5e691a62317894/LICENSE)
