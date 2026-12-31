# Muximux on Umbrel

A searchable dashboard for your homelab

## Claim your dashboard

Open the web container terminal in Umbrel and privately run `cat /app/data/.setup-token`. Enter the one-time token in the setup wizard and create a built-in administrator with a unique password. After successful setup the token file disappears. Keep the Umbrel login enabled. Only use this dashboard alongside trusted apps on the same host, because cookies are not port-specific.

## Add links

Use Apps & Groups to add trusted HTTPS destinations. Choose New tab, disable proxying and leave health checks off. Ctrl+K searches saved apps. Use a local icon or a built-in Lucide icon. Screenshots from the upstream project illustrate the catalogue, dashboard and theme choices. Apps shown are not bundled.

## Limits and data

This intentionally isolated dashboard has no Docker socket, host mounts or direct published ports. Use browser-side shortcuts, not discovery, server-side actions, remote icons, TLS gateways or embedded authentication. Never put secrets in links. A one-shot helper sets ownership of the private storage directory. The web service runs as UID 1000 with no capabilities. Console output is suppressed because upstream prints the one-time setup token. Stop the app before backing up `data/storage`. Protect the backup as private data.
