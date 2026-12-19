# Folio on Umbrel

[Folio](https://foliowiki.online) stores each wiki space in Git. Use a local repository on your Umbrel or connect an existing one. You can edit documents together, plan work in tables, draw on whiteboards and search the links between pages. AI is optional.

## Start a wiki

1. Install **Folio** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store) on umbrelOS 2.0 or later. Allow about 2 GB of free memory and 10 GB of free disk space to start. The first download includes Chromium for PDF export.
2. Open the app from your Umbrel dashboard and trust the Umbrel HTTPS certificate on your device. The default address is [https://umbrel.local:4870](https://umbrel.local:4870). Use your device’s actual name if it differs. Folio uses that address for invitation and share links. HTTPS also enables offline browser storage and Git imports.
3. On **First run**, enter your name, email and a new password. Select **Create and log in**. This account becomes the Folio administrator. Store the password separately from your Umbrel password.
4. Create an empty space, add a page and write a few lines. Use **Sync** to commit changes. To keep daily notes, enable **Journal** in the space menu. You can choose how newly created pages open under the Umbrel app settings. The default is reading mode. Choose `live` for the visual editor or `source` for Markdown. Each space can override this choice.

## Access and integrations

Keep **Require Umbrel login** enabled, especially during first setup. The browser, REST API, public sites, invitations and shared pages all require an Umbrel session by default. A Folio share link alone will not give a guest access through this gateway. Do not share your Umbrel password.

For a local MCP client, create a token in the Folio user menu under **API tokens**. Start with read access. Configure the client for Streamable HTTP at `https://umbrel.local:4870/mcp` and send the token as a bearer credential. Use your actual hostname and trust the Umbrel certificate on that client. Only the exact `/mcp` route skips the Umbrel login. Folio requires a token there. OAuth discovery and cloud connectors that require a public URL are outside this setup. Revoke unused tokens in Folio.

For **Folio AI**, configure a provider in Folio. An external provider may receive prompts and wiki content, and may bill you for usage. Leave it unconfigured for a local wiki. Review the permissions of any agent or Git integration before granting write access.

## Storage and recovery

- `data/folio/` contains the Git repositories, uploads and assistant data.
- `data/postgres/` contains the PostgreSQL 17 database, including users, permissions and collaboration state.
- Redis 7 keeps transient state such as presence and rate limits. It starts empty after a restart.

Use Umbrel backups. For a manual copy, stop the app and copy the entire data directory together. Protect your backups and Umbrel recovery information. The database password and Folio encryption secret are derived separately from your Umbrel seed. Restoring only the files on a device with different secrets can prevent database access and decryption of saved credentials. A Git remote alone cannot restore the database or all uploaded assets.

The package uses the [upstream 0.4.11 image](https://github.com/evergreen-it-dev/folio/releases/tag/v0.4.11) on AMD64 and ARM64. The server runs as UID 1000. PostgreSQL and Redis are on an internal network shared only with the server. No service publishes a host port directly.

[Upstream installation guide](https://github.com/evergreen-it-dev/folio/blob/v0.4.11/docs/INSTALL.md) · [MCP guide](https://github.com/evergreen-it-dev/folio/blob/v0.4.11/docs/MCP.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
