# ZITADEL on Umbrel

An identity provider for single sign-on, passkeys and access control

## Sign in for the first time

1. Install ZITADEL from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store) on umbrelOS 2. Trust the Umbrel LAN certificate on your device. Allow a few minutes for PostgreSQL and the initial setup.
2. Launch the console from your dashboard, typically at `https://umbrel.local:8966/ui/console/`. Use the exact local hostname on the certificate. Keep that name stable. ZITADEL uses it to identify your instance.
3. Enter **admin@zitadel.invalid**. Type **Z1!** and paste the full password from Umbrel’s app settings directly after it, with no space. The prefix supplies the uppercase letter, digit and symbol required by ZITADEL. Use that combination again for **Current Password**, set a new password and save it securely. Umbrel continues to show the original setup value.
4. Configure outgoing mail in the instance settings. Replace the placeholder email in the administrator profile with an address you control, verify it and enable a second factor. Test recovery and set up another trusted administrator before enforcing multifactor authentication across the organization.

## Connect an app

Open **Projects**, create a project and add an application. Select the application type, then enter the exact redirect URI supplied by your client. For OpenID Connect, copy the client ID and any required secret to that app. Use the HTTPS origin without a trailing slash as the issuer, for example `https://umbrel.local:8966`. Check the issuer and endpoints at `/.well-known/openid-configuration`. For SAML, use the service provider’s metadata in the SAML setup.

Every client, including a server exchanging authorization codes, must resolve the Umbrel LAN hostname and trust its certificate. Some containers do not resolve mDNS names or trust the Umbrel CA by default. Configure name resolution and certificate trust in the client. A bare IP, a Tor address or another hostname changes the issuer. Plan [domain changes](https://zitadel.com/docs/self-hosting/manage/custom-domain) before connecting clients.

## Access and storage

ZITADEL provides its own login. The Umbrel login screen is disabled for this app so that discovery, sign-in redirects and token exchanges can work without a dashboard session. Anyone who can reach the app can reach the sign-in page and public endpoints. New user and organization registration are disabled by default. Use a trusted LAN with trusted apps on the shared Umbrel hostname. For an internet-facing identity service, use a dedicated hostname and review the [production checklist](https://zitadel.com/docs/self-hosting/manage/productionchecklist).

Umbrel terminates HTTPS. Caddy sends login requests to Login V2 and forwards console and API traffic over HTTP/2 to ZITADEL. No service publishes an extra host port or mounts the Docker socket. A non-superuser database role runs initialization, migrations and the API. Only the setup job receives the initial administrator password. The login service reads its service token from a read-only mount.

Back up the full app with Umbrel and retain your Umbrel recovery information securely. For a manual backup, stop the app and copy **both** `data/postgres` and `data/bootstrap` together. Protect the latter like a password. It contains the Login V2 service token. The master key, session secret and database passwords are derived from the Umbrel seed. Losing the original master key makes encrypted data unreadable. Restore on the same PostgreSQL major version with the original seed, hostname, port, ownership and permissions. Verify sign-in and an existing project before reconnecting clients.

[ZITADEL 4.22.0](https://github.com/zitadel/zitadel/releases/tag/v4.22.0) · [Login service account](https://zitadel.com/docs/self-hosting/manage/login-client) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
