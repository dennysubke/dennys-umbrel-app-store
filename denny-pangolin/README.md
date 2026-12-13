# Pangolin on Umbrel

A secure gateway to your private apps and networks

This package runs the [Pangolin Community Edition server](https://github.com/fosrl/pangolin) on 64-bit AMD or ARM machines with umbrelOS 2.0.1. You can set up the owner and explore the dashboard over local HTTPS before configuring DNS. Serving resources and connecting remote clients require the domain setup below. If you already have a Pangolin server elsewhere, you can use [Newt](https://github.com/fosrl/newt) to connect a site to that server.

## Create the first administrator

1. Install **Pangolin** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate on your device. Keep the router unchanged during setup.
2. Open **Settings → Troubleshoot** in Umbrel and select **Pangolin**. Find the line beginning with `Token:` under **SETUP TOKEN** in the pangolin service logs. Copy only the 32 characters after the label. Anyone with this token and dashboard access could claim an unconfigured installation. Keep your logs private.
3. Launch Pangolin from the Umbrel dashboard, usually at `https://umbrel.local:8972`. Enter the token, your email and a strong, unique password. Sign in, enable two-factor authentication and store your recovery codes. The token can only be used once.
4. Create an organization. For remote use, complete the domain setup before adding sites or resources. The initial `pangolin.home.arpa` domain is a placeholder for setup.

If you cannot find the token, restart the app and check the new logs. On the Umbrel host you can also run the following command before the first account exists.

```sh
sudo docker logs denny-pangolin_pangolin_1 2>&1 | grep '^Token:'
```

## Enable access through your own domain

You need a domain you control and a public IP address reachable on the ports below. A connection behind carrier-grade NAT usually cannot receive this traffic. If your router already forwards 80 or 443 to a different service, plan that change before continuing.

1. Choose a dedicated base domain, for example `access.example.org`. Point `pangolin.access.example.org` and `*.access.example.org` at the public address with DNS-only records. Only publish an AAAA record if the same routes work over IPv6.
2. Give the Umbrel a stable LAN address. Configure only the forwards you need from the table. The dashboard hostname must resolve and be reachable on standard HTTPS from inside your network too. This may require NAT loopback or a local reverse proxy that maps port 443 to 19443.
3. In Umbrel’s Pangolin settings enter `access.example.org` in **PANGOLIN_DOMAIN** and your contact address in **PANGOLIN_ACME_EMAIL**. Omit the scheme, wildcard, port and path. Save both. The app checks for an existing administrator before enabling public web routes.
4. Open `https://pangolin.access.example.org` and verify the certificate. Umbrel’s launch button now redirects to that hostname. External visits use Pangolin’s own authentication. Restrict administrator access and keep the software updated.

| Router port | Umbrel port | Purpose |
| --- | --- | --- |
| TCP 80 | TCP 19080 | Let’s Encrypt HTTP challenge and redirects |
| TCP 443 | TCP 19443 | Dashboard, HTTPS resources and WebSockets |
| UDP 51980 | UDP 51980 | WireGuard connections for sites |
| UDP 21820 | UDP 21820 | Client coordination and relaying |

Keep port **8972**, the Umbrel dashboard and the internal APIs private. Do not forward the router directly to Umbrel ports 80 or 443. The package reserves the four forwarding ports when installed. Gerbil listens on UDP from startup. Traefik starts its two internet-facing web listeners only after the domain setup. No router rules or DNS records are created automatically.

## Connect an app

1. Under **Sites**, add a local site for services reachable from the Umbrel network, or create a Newt site and run its connector on the remote network. Keep the connector secret on the remote device.
2. Under **Public Resources**, create an HTTPS resource such as `photos.access.example.org`. Set its target to the service’s reachable LAN address, protocol and port. Use a valid upstream certificate for HTTPS targets. Loopback and Pangolin’s internal services are excluded as local targets.
3. Keep authentication enabled. Choose which users or roles can sign in. Test from another network in a private browser window before sharing the URL. A shareable link grants access to anyone who receives it. Give it a short lifetime and revoke it when no longer needed.

The package supports the web proxy and WireGuard tunnels. It does not publish arbitrary TCP or UDP resource ports or HTTP/3. No SMTP service is configured, so do not rely on email resets or invitations. The ACME email is used for certificates.

## Recovery and backup

- **Return to LAN setup** by removing the router forwards and clearing both domain settings in Umbrel. Open the app from the dashboard again. The local URL uses Umbrel’s hostname. Review existing resource hostnames and connector endpoints before changing a domain.
- **Certificate problems** usually require checking public DNS, port translation and inbound TCP 80 from a different network. The dashboard will redirect to the configured hostname even if certificate issuance fails. Clear both settings to recover local access.
- **Backups** should include the entire app data directory while Pangolin is stopped. Keep SQLite data, Gerbil’s private key, certificate storage and the corresponding Umbrel secrets together. Restore with file ownership and permissions preserved. Retain the domain settings separately. The configuration files are regenerated at startup.

## Package details

The package pins multi-architecture images for [Pangolin 1.28.3](https://github.com/fosrl/pangolin/releases/tag/1.28.3), [Gerbil 1.6.1](https://github.com/fosrl/gerbil/releases/tag/1.6.1) and [Traefik 3.7.22](https://github.com/traefik/traefik/releases/tag/v3.7.22). The [Badger 1.8.0](https://github.com/fosrl/badger/tree/v1.8.0) middleware is bundled under its [MIT license](hooks/badger/LICENSE) so Traefik can start without downloading plugins. Only Gerbil receives NET_ADMIN and NET_RAW in the shared gateway namespace. No host networking, Docker socket or kernel module loading is required by the containers. The host kernel must support WireGuard.

Both dashboard routes require HTTPS. The [HTTPS hook](hooks/https.cjs) restores the original scheme on loopback authentication requests from Pangolin’s web interface to its own API. This keeps the session cookie marked `Secure` for browser logins. The installation tests check the cookie in Chromium and through the API.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-pangolin) shows the Community Edition with sample data. The [Pangolin mark](https://github.com/fosrl/pangolin/blob/1.28.3/public/logo/pangolin_orange.svg) belongs to Fossorial.

[Self-hosting guide](https://docs.pangolin.net/self-host/quick-install) · [DNS and networking](https://docs.pangolin.net/self-host/dns-and-networking) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
