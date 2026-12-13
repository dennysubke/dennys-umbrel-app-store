# Fluxer on Umbrel

This community package runs the [Fluxer server](https://github.com/fluxerapp/fluxer) and web app together. Accounts, communities, search and file storage belong to this instance. An account on fluxer.com is separate. Fluxer Platform AB maintains the software, and Denny’s Umbrel App Store maintains this package.

## First launch

1. Use umbrelOS 2.0 or later on AMD64 or ARM64. Allow two CPU cores, 2 GB of available RAM and 20 GB on a local Linux SSD for a small group. Allow 4 GB of RAM for a busy server. Keep the database off network shares and SD cards.
2. Install Fluxer and trust the local Umbrel HTTPS certificate on every device. The first launch initializes PostgreSQL, encryption keys and search and can take several minutes.
3. Open Fluxer from the dashboard, typically at `https://umbrel.local:8984`. Use the actual hostname shown by Umbrel on all devices. A raw IP address or another alias can break login and media links.
4. Choose **Get started**. Paste the password shown under **Default credentials** for Fluxer in Umbrel into **Setup token**. This replaces the terminal step in the wizard. Keep it private until you have claimed the first admin account.
5. Choose the sign-in method carefully. It becomes permanent when the first account is created. **With a username** works without SMTP. Create a separate admin password and save the recovery kit offline. For email sign-in, follow the [email guide](https://docs.fluxer.com/operator/email/).
6. Keep registration by invitation. Finish setup and create invitation links in the admin panel for other members. They use their own Fluxer accounts and do not need your Umbrel credentials.

Fluxer handles its own login, mobile clients and WebSockets. Anyone who can reach the app can reach the sign-in screen. Keep it on your trusted LAN unless you intentionally publish it. Your browser needs a trusted secure connection and permission to use the microphone or camera.

## Network and calls

| Port | Purpose |
| --- | --- |
| 8984 TCP | Umbrel HTTPS, web app, discovery, API, WebSocket gateway and LiveKit signalling |
| 7881 TCP | LiveKit media fallback |
| 7882 UDP | LiveKit media |

Umbrel terminates HTTPS. The unencrypted edge on port 8080 stays on a dedicated Docker network. No direct web port, database port, host network, privileged app container or Docker socket is required.

The app advertises the host IPv4 address selected by the LAN route. On a device with multiple network interfaces, set **FLUXER_LIVEKIT_NODE_IP** under Fluxer’s advanced app settings to the address other devices can reach. Restart Fluxer after an address change. If calls connect without audio or video, check the advertised address, certificate, browser permissions and both media ports.

For a public deployment, choose the final hostname before setup. Set **FLUXER_DOMAIN** to the bare hostname and **FLUXER_PUBLIC_PORT** to the external HTTPS port, usually 443. Forward the entire site, including WebSocket upgrades and `/.well-known/fluxer`, to the Umbrel HTTPS endpoint. Have the reverse proxy trust the Umbrel CA and use the LAN certificate name for upstream TLS. Open the public origin after this change. Passkeys are tied to the original hostname.

A web tunnel handles signalling only. For remote calls provide a reachable public IPv4 address in **FLUXER_LIVEKIT_NODE_IP** and route both media ports unchanged, or use an [external voice server](https://docs.fluxer.com/operator/voice-servers/). No router or DNS changes are made by this package.

## Data and maintenance

The pinned [upstream image](https://github.com/fluxerapp/fluxer/releases/tag/fluxer-release%402026.1213.174433) runs as UID and GID 1000. Its built-in health check covers the supervised services. The shutdown grace period allows PostgreSQL to finish writing.

All state is stored in `data/fluxer`, mounted as `/var/lib/fluxer`. Keep backups private because they contain keys and messages. Stop the app before a raw data copy or use [Fluxer’s backup and restore procedure](https://docs.fluxer.com/operator/backups/) for a consistent live backup. Copy exported backups off the device. Manage updates through Umbrel.

[Upstream source and AGPL-3.0-or-later licence](https://github.com/fluxerapp/fluxer) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
