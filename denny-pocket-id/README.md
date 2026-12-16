# Pocket ID on Umbrel

[Pocket ID](https://pocket-id.org) lets several applications use the same passkey login through OpenID Connect. This community package runs the upstream 3.1.0 image on AMD64 and ARM64. It includes SQLite and needs no other Umbrel app.

## Set up the first administrator

1. Install and trust the Umbrel LAN certificate on your device. Sign in to your Umbrel dashboard and open Pocket ID, typically at `https://umbrel.local:1411`. Use the name shown by your Umbrel if it differs.
2. Enter your username and email address, then select **Create admin account**. Optional features can stay off. Select **Continue** and **Add passkey**. There is no preset Pocket ID password.
3. Add a backup passkey on a second device under **My account → Passkeys**. Test a new sign-in before you close your original session. Give trusted people access through **Administration → Users**.

The setup page and its registration API require an Umbrel session with access to this app. Finish setup before granting access to others. After setup, Pocket ID handles its own accounts and permissions. Anyone who can reach the port can access the sign-in page and public protocol endpoints. Keep the installation on a trusted network. Only install applications you trust on the same host.

## Connect an app

1. Check that the browser **and the other app’s server** can resolve the Umbrel hostname and trust its certificate. Many containers cannot resolve `.local` names or use your browser’s trust store. Check discovery from the server before configuring sign-in. Use a dedicated hostname with working DNS and a trusted certificate if necessary.
2. Copy the exact callback URL from the other app to **Administration → Clients → Add client**. Select the appropriate client type. Limit access to specific groups if needed.
3. Enter the client ID and, for confidential clients, the secret in the other app. Save the secret securely when it is first shown. Use the same HTTPS origin for the issuer and discovery.

| Setting | Example for the default Umbrel hostname |
| --- | --- |
| Issuer | `https://umbrel.local:1411` |
| Discovery | `https://umbrel.local:1411/.well-known/openid-configuration` |
| Common scopes | `openid profile email` |

Keep an independent way to sign in to each client until you have tested the connection. Never disable certificate validation to fix a DNS or trust issue.

## Using a dedicated hostname

Leave `APP_URL` unset for local use. A different hostname changes the passkey domain and issuer. Plan this before inviting anyone or adding clients.

Complete the initial administrator setup locally. Configure DNS and a reverse proxy for your dedicated HTTPS hostname. Forward to the Umbrel HTTPS gateway on port 1411 using its LAN name and trusted CA. In Umbrel’s advanced settings for Pocket ID, set `APP_URL` to the final origin, for example `https://id.example.org`, without a path. This setting does not create DNS records, certificates or proxy rules.

Use the [administrator recovery procedure](https://pocket-id.org/docs/troubleshooting/account-recovery) on the Umbrel host to sign in once at the new origin. Replace `YOUR_USERNAME` with your own Pocket ID administrator username.

```sh
sudo docker exec denny-pocket-id_web_1 /app/pocket-id one-time-access-token YOUR_USERNAME
```

Open the printed link privately, register two passkeys on the new hostname and test sign-in. Use that address from now on. Existing users need new passkeys and any existing OIDC clients need the updated issuer. If you have not enrolled anyone else, you can clear the override to return to the original LAN hostname and use its original passkey.

## Storage and recovery

- Stop Pocket ID before a manual backup. Copy all of `data/pocket-id`, which includes the SQLite databases and uploaded files. Treat the backup as sensitive. The cache and temporary files are disposable.
- Umbrel supplies the app-specific encryption key through `APP_SEED`. Retain the original key securely alongside your recovery plan. A database copy alone cannot restore encrypted secrets on a host with a different seed. Follow the [upstream backup guide](https://pocket-id.org/docs/setup/backups) before moving machines. Preserve your original hostname.
- Only the Umbrel gateway publishes TCP 1411. The application runs as UID and GID 1000 on a separate Docker network with a read-only root filesystem. Analytics and the in-app version check are off. Pocket ID may fetch authenticator metadata and app icons.

[Client guide](https://pocket-id.org/docs/setup/connect-an-app) · [Reverse proxy](https://pocket-id.org/docs/setup/reverse-proxy) · [Release notes](https://github.com/pocket-id/pocket-id/releases/tag/v3.1.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
