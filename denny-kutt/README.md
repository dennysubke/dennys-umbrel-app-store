# Kutt on Umbrel

[Kutt](https://github.com/thedevs-network/kutt) turns long URLs into editable short links. This package runs the official AMD64 and ARM64 image with a local SQLite database. It needs no separate database, cache or external account.

## First launch

1. Open Kutt from Umbrel. Trust your Umbrel's local HTTPS certificate on devices that will use these links.
2. Create the first administrator with your email and a unique password. Sign in with those credentials. Keep **Require Umbrel login** enabled.
3. Paste a URL and open **Show advanced options** to choose an alias, a password or an expiration time. For example, enter `rsvp` to create a link ending in `/rsvp`.
4. Copy the link or select the QR code in the links table. Try it on a second device before printing the code.

## Sharing and privacy

By default, links use the Umbrel device's local HTTPS hostname and port 28419. People who can reach your Umbrel can follow a short link without an Umbrel account. Set a link password when the destination should be restricted. Visitors can preview an unprotected destination by appending `+` to its short URL. Kutt records visit counts and aggregate browser, operating system, country and referrer data.

The Umbrel gateway protects the dashboard, setup, account and admin routes. Kutt handles guest redirects, link passwords and authentication for the v2 links API. For integrations, generate an API key in Kutt settings and send it in the `X-API-Key` header to `/api/v2/links`. Anonymous creation and open registration are disabled.

## Optional settings

- **Public links** require a domain with DNS, HTTPS and a reverse proxy that preserves the host and forwards requests to the Kutt app port. Configure those first. Set `DEFAULT_DOMAIN` to the hostname, such as `go.example.org`, without a scheme or path. Changing this setting does not configure DNS or certificates. Keep the old address reachable for previously shared links.
- **Email recovery** requires an SMTP account. Configure the mail server, port, user, app password and sender address in Umbrel app settings, then enable `MAIL_ENABLED`. Use `MAIL_SECURE=true` for implicit TLS on port 465 or `false` for STARTTLS on 587.
- **Storage** lives under `data/kutt`. The database contains accounts, links, API keys and statistics. Stop the app before copying the folder manually and protect backups accordingly.

## Package details

Kutt runs as UID 1000 on its own Docker network with a read-only root filesystem. Umbrel supplies the signing secret and HTTPS gateway. Small read-only templates give the short link column room for the local port, provide the search control expected by Kutt 3.2.7 and load the dashboard once after authentication. Check these templates against the corresponding upstream views when updating Kutt.

[Upstream release](https://github.com/thedevs-network/kutt/releases/tag/v3.2.7) · [Kutt API](https://docs.kutt.to) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
