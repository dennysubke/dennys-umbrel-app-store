# Manifest LLM Gateway on Umbrel

[Manifest](https://manifest.build) gives each app a key and a choice of models at a single OpenAI-compatible URL. Use routing rules to pick a model, add fallbacks, and compare token usage and cost by key or project.

## Connect your first app

1. Open **Manifest LLM Gateway** in Umbrel over HTTPS. Create the first administrator account with your own email and password. Further registrations are closed. Save the password because outbound email for password resets is not configured.
2. Connect a provider from the sidebar. For local inference, install the optional [Ollama app](https://apps.umbrel.com/app/ollama) on the same Umbrel and download a model. Manifest checks the host on port 11434. For a hosted model, supply your own provider credentials and check its fees.
3. In **Keys**, create a key for your app. Open **Advanced settings** before creating it to review **Enable logs** and **Autofix**. Choose a default model in **Routing** and add a fallback if desired.
4. Copy the gateway URL and the Manifest key from the key's settings into your client. Use the actual hostname printed by Manifest, usually `https://umbrel.local:2099/v1`. The client must resolve that name and trust Umbrel's local certificate authority. Use the model ID `auto` for the configured route or pick an ID returned by the models endpoint.

To list models from a computer on your LAN, install the Umbrel CA in your client's trust store. With the gateway key in the `MANIFEST_KEY` environment variable, run the following command using your Umbrel's hostname.

```sh
curl --fail --show-error https://umbrel.local:2099/v1/models \
  -H "Authorization: Bearer ${MANIFEST_KEY}"
```

## Access and privacy

Keep **Require Umbrel login** on. Setup, sign-in and the management API sit behind Umbrel. Four routes use Manifest's own key authentication so clients never need an Umbrel session.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/v1/models` | List models available to a key |
| POST | `/v1/chat/completions` | Chat Completions |
| POST | `/v1/responses` | Responses |
| POST | `/v1/messages` | Messages |

Keep the gateway on your trusted network. Anyone holding a working key can use its connected providers. Use a separate key for each app, set spending limits and revoke unused keys. The remote MCP server is disabled. Neither container publishes a port, and PostgreSQL lives on a private network.

- The new key dialog starts with **Enable logs** on. Disable it for sensitive conversations. The daily cleanup removes recording files older than seven days by default. You can change this interval in Umbrel. Shorter intervals can delete existing recordings. Request metadata, usage totals and cost history are separate.
- A hosted provider receives the requests routed to it, including any fallback calls. For local inference, choose only local models and leave hosted Autofix off. Manifest still checks external model catalogs for updates.
- The package disables anonymous usage telemetry, upstream version checks and hosted Autofix. The **Autofix** switch for a key can appear on even while the server blocks the feature. Enabling it in Umbrel allows eligible failed requests from opted-in keys to reach Manifest's external repair service. Review existing keys before enabling it.
- In Umbrel, you can also cap concurrent requests per workspace. The default is ten.

## Backups and updates

Stop the app before a manual backup. Keep `data/postgres` and `data/recordings` together with the recovery information for the original Umbrel. Separate secrets derived from that installation protect PostgreSQL, sign sessions and encrypt provider credentials and recordings. Changing the seed can make existing data inaccessible. Protect the entire backup because the database also contains unencrypted metadata.

Manifest runs its migrations on startup. The package pins the official Manifest and PostgreSQL 16 image indexes for Linux AMD64 and ARM64. The icon uses the [upstream peacock](https://github.com/mnfst/llm-gateway/blob/manifest@6.34.2/packages/frontend/public/favicon.ico). The gallery shows a local instance with sample data. See [LICENSE](LICENSE).

[Release notes](https://github.com/mnfst/llm-gateway/releases/tag/manifest%406.34.2) · [Self-hosting guide](https://github.com/mnfst/llm-gateway/blob/manifest@6.34.2/docker/DOCKER_README.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
