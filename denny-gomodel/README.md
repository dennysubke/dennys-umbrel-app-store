# GoModel on Umbrel

Use one gateway address for multiple AI clients. Give each app its own key, limit its model access and follow its usage in the dashboard. The gallery uses fictional activity from a test provider. A fresh installation starts without providers or model credits.

## Connect a client

1. Open **GoModel** from Umbrel over HTTPS. Paste the password shown by Umbrel for this app into **Master key or bearer token** and choose **Unlock dashboard**. This gives full administrative access. Use a trusted browser because it saves the key in local storage.
2. Choose **Providers → Add Provider**. Enter your own provider credentials or connect a local model server. For an optional [Ollama](https://apps.umbrel.com/app/ollama) installation listening on port 11434 on this Umbrel, download a model in Ollama first. Select the Ollama provider and use `http://host.docker.internal:11434/v1` as its base URL. Check **Models** for available IDs.
3. Choose **API Keys → Create API Key**. Name the client, give it a user path such as `/studio/research`, pick the allowed models and grant only the needed API group. Leave admin access off. Save the new key immediately. Its full value appears only once.
4. Set an OpenAI-compatible client's base URL to `https://umbrel.local:18901/v1`. Replace the hostname with your Umbrel's actual HTTPS name and trust its local certificate authority on the client. Use the new client key. To list its models, set `GOMODEL_KEY` in your shell and run the command below.

```sh
curl --fail --show-error https://umbrel.local:18901/v1/models \
  -H "Authorization: Bearer ${GOMODEL_KEY}"
```

In **Models → New virtual model**, point a stable name at a provider model. You can later change that target without updating your clients. Use **Budgets** to set a spending limit on a user path. Costs depend on available prices and token counts. Check the provider's own billing controls too.

## Access and storage

Keep **Require Umbrel login** enabled. Only the Umbrel proxy joins the shared network. The gateway has no published Docker port. The following endpoints use GoModel key authentication directly so that clients can connect without an Umbrel browser session.

| API | Routes |
| --- | --- |
| Models | `/v1/models` and subpaths |
| OpenAI | `/v1/chat/completions`, `/v1/responses` and its subpaths, `/v1/embeddings` |
| Anthropic | `/v1/messages`, `/v1/messages/count_tokens` |
| Gemini | `/v1beta/models` and subpaths, `/v1beta/decisions` |

The dashboard, administration, MCP, passthrough and other routes stay behind Umbrel login. Use a separate key per client and deactivate unused keys. Anyone with a valid key can use its permitted models and incur charges.

Requests go to the provider you select. GoModel retrieves its public [model and pricing catalog](https://github.com/ENTERPILOT/ai-model-list) from GitHub. Automatic version checks are disabled. The request log retains metadata for 30 days and usage history for 90 days. Logging of request and response bodies, headers and guardrail steps is off.

SQLite and app state live under `data/gateway`. GoModel encrypts dashboard-managed provider secrets with a separate key derived from Umbrel. Protect the whole database and your Umbrel recovery words. Keep them separately. Stop the app before a manual copy of the complete data directory. Restoring provider credentials requires the same Umbrel secrets.

[GoModel documentation](https://gomodel.enterpilot.io/docs) · [Upstream release](https://github.com/ENTERPILOT/GoModel/releases/tag/v0.2.16) · [Image](https://hub.docker.com/r/enterpilot/gomodel)
