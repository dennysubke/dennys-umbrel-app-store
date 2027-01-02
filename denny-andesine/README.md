# Andesine on Umbrel

A shared workspace for team handbooks, guides and API docs

This independent package uses the [January 1, 2027 snapshot](https://github.com/vriteio/andesine/commit/997a828a5a8cae15e7adeff410ec562ace6e1459) of Andesine by Vrite. The version is the snapshot date. The [build repository](https://github.com/dennysubke/andesine-umbrel) provides a single image index for Linux AMD64 and ARM64.

## First visit

1. Install Andesine from Denny’s Umbrel Community Store. Keep **Require Umbrel login** on. Allow a few minutes for the initial image downloads, database migrations and search startup.
2. Open it from the dashboard using your Umbrel HTTPS hostname. Trust your Umbrel certificate on this device. The default address is `https://umbrel.local:18897`. Use the name shown on your dashboard if it differs.
3. Enter the app password from Umbrel and select **Open local workspace**. Choose **Knowledge base**, **Product docs** or another starter. Use the same app password to sign back in.
4. Type `/` to insert a block. Press **Ctrl+K** or **Cmd+K** to search. Indexing new content can take a few seconds.

The app password signs into a single owner identity, `owner@umbrel.invalid`. This is a reserved local address. Keep the password private. The owner sign-in checks the origin and uses Better Auth sessions with an internal one-time code. Repeated failed attempts temporarily limit sign-in.

## Optional services

To use invitations and additional accounts, open Andesine’s environment settings on Umbrel. Provide an SMTP host, port, username, password and a sender address approved by your mail provider. Use `SMTP_SECURE=true` for implicit TLS, usually on port 465. With STARTTLS on port 587, use `false`. Each person needs access through Umbrel as well as an Andesine login. Do not share the Umbrel owner password with collaborators.

Keyword search works locally. AI is off without an API key. Check your provider, endpoint, model names, data handling and costs before enabling it. An AI provider can receive document text, queries and images. The default endpoint is OpenRouter. The embedding model must support 1536 dimensions.

This installation is intended for private use. Public publishing endpoints, external OAuth, extensions, billing, unauthenticated API access and third-party callbacks are outside this configuration. Opening it via an IP address, a different hostname or a tunnel can break origin checks.

## Storage and recovery

PostgreSQL stores the workspace, Garage stores uploaded images, Typesense indexes text and separate Redis instances handle application state and jobs. An internal gateway routes the website, API, collaboration sockets and signed image reads. Only the authenticated Umbrel proxy connects to the Umbrel network. Each app container runs as UID 1000, drops Linux capabilities and uses no-new-privileges. No service publishes a host port directly.

Stop the app before a manual backup and copy the entire `data` folder together. Keep the Umbrel recovery information and any custom settings safe. Secrets for database access, encryption, sessions and the object store depend on the original Umbrel installation. A folder copy alone on another installation may be unusable. Restore on the same installation with the same keys and version before upgrading. Keep the previous backup for rollback.

The source archive on the sign-in page includes the modified source and build recipe. See LICENSE and NOTICE. Use the [Community Store issue tracker](https://github.com/dennysubke/dennys-umbrel-app-store/issues) for packaging issues. Remove passwords, cookies and signed URLs from reports.
