# Movim on Umbrel

An XMPP client for chats and community blogs

Open Movim from the Umbrel dashboard and sign in with an XMPP address such as `name@example.org` and its password. The first launch prepares PostgreSQL and starts the Movim daemon. Trust your Umbrel’s local HTTPS certificate on devices you use with the app.

Movim hosts the web interface to your XMPP account. You can use an existing provider, including a separately hosted Prosody or ejabberd server. Room hosting, file uploads, publish-subscribe communities and message archives depend on the features your provider offers. You can find a provider through [join.movim.eu](https://join.movim.eu/).

## Instance administration

After your first successful sign-in, open the **web** container terminal in the Umbrel app settings. Substitute your own full XMPP address and run the following command. Sign in again to see the administration settings.

```sh
php /var/www/movim/daemon.php setAdmin name@example.org
```

To remove the role later, run the same command with `--remove`. Movim handles sign-in. People who can reach the instance can use their own accounts and read pages published as public. The Movim administration settings let you restrict sign-in to particular XMPP domains.

The Umbrel integration keeps incoming page requests from clearing a pending XMPP sign-in and waits for Movim’s web session before leaving the login screen. The client can find its session cookie alongside other apps on the same hostname.

## Public access and calls

For a public instance, point your HTTPS reverse proxy at the Umbrel app on port **4592**. Preserve the browser’s Host header and forward WebSocket upgrades on `/ws/`. When connecting to Umbrel over HTTPS, use its LAN certificate hostname for TLS and trust the Umbrel CA. Enter the full external HTTPS URL in **Advanced settings → DAEMON_URL**, save, and open the public address. Leaving the setting unset uses the local Umbrel URL.

One-to-one and small mesh calls use WebRTC. For wide conferences, an XMPP administrator can configure a Galener component and a reachable STUN/TURN service, then enter the component name, address, port and shared secret in advanced settings. The Movim image includes Galène. [Movim conference setup](https://github.com/movim/movim/blob/v0.35.5/doc/GALENER.md)

## Data and backups

Use Umbrel backups for the entire app. PostgreSQL holds Movim’s local account records, settings and cached content. The app data directory also holds avatars, emoji packs, public caches and the daemon’s push keys. Restore these together with the original Umbrel secrets. An independently hosted XMPP server has its own accounts, archives and uploaded files and needs its own backup.
