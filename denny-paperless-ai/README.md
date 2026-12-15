# Paperless-AI on Umbrel

[An AI document archive that answers questions with sources](https://github.com/clusterzx/paperless-ai)

## Set up your archive

Open Paperless-AI from the Umbrel dashboard, usually at `https://umbrel.local:2350`. Sign in as **admin** with the password under **Default credentials** in Umbrel. You can change it under **Settings → Account**. Umbrel continues to display the initial password.

Choose an archive and an AI provider in the setup assistant. You can choose which documents to analyse, how to write titles and which language to use. Start with manual processing or a trigger tag if you want to test on a few files first.

| Archive | Getting started |
| --- | --- |
| Built-in archive | Name the first library, then add a file under **Inbox**. Paperless-AI stores originals, metadata and its search index on your Umbrel. |
| Paperless-ngx | Enter its base URL and a dedicated user's API token from **Profile → API Auth Token**. For the official app on the same Umbrel, use its LAN address, for example `http://192.168.1.50:2349`. Replace the IP with your Umbrel's address. |

Give the Paperless-ngx user view and change permissions for the documents, tags, correspondents, document types and custom fields you want to process. Test the connection before enabling automation. Changes can be written back to Paperless-ngx. Keep using its own consume folder for scans.

## Choose a model

- **Local** — Install Ollama separately and download a model that fits your hardware. Select **Ollama**, enter `http://ollama_ollama_1:11434` for the official Umbrel app and select the installed model. Keep embeddings local for **Ask your archive**. The first use of local embeddings or PaddleOCR downloads model files.
- **Hosted** — Select a provider such as OpenAI or Anthropic, or enter an OpenAI-compatible endpoint. Supply your own credentials. Document text and prompts go to the selected service. Vision models can also receive page images. Check the provider's terms and costs before processing private files.

No language model is bundled. For another machine, use a URL reachable from the container. `localhost` points to Paperless-AI itself.

## Optional scanner inbox

1. Under **Folder access → Scanner inbox** in Umbrel, choose a dedicated, writable folder for incoming scans. It starts in private app storage. Never select your archive, home directory or a general downloads folder.
2. With the built-in archive, go to **Settings → Archive & connection → Watch folder**. Set the path to `/scans`. Under **Afterwards**, choose **Move it to .done/** to retain the source files. The upstream default deletes them from the inbox after import.
3. Save and drop in a test scan. Under **Inbox → Recent intake**, check its status. Rejected files go to `.failed/`. Watch folder monitoring stays off until you configure it.

## Storage, access and backups

| Umbrel app data | Container path | Contents |
| --- | --- | --- |
| `data/app` | `/app/data` | Settings, credentials, databases, models, the built-in library and local backups |
| `data/scans` | `/scans` | Default scanner inbox. A custom folder replaces this mount only. |

Use **Settings → Backup** and keep an encrypted copy off the device. Protect any copy of app data as it contains credentials. Back up Paperless-ngx and external scanner folders separately. Umbrel provisions the first account before the server starts, so the first-run restore wizard is unavailable. Follow the [restore instructions for an existing installation](https://github.com/clusterzx/paperless-ai/blob/v4.11.0/docs/guide/backup.md) or restore your Umbrel backup.

Umbrel terminates HTTPS. Paperless-AI handles logins, API keys and WebDAV. Keep access within a trusted network or VPN. The container runs as UID and GID 1000 with a read-only root filesystem. Only app data, the chosen inbox and temporary files are writable. It uses the original [4.11.0 CPU image](https://github.com/clusterzx/paperless-ai/releases/tag/v4.11.0) pinned by digest for AMD64 and ARM64.

[Documentation](https://github.com/clusterzx/paperless-ai/tree/v4.11.0/docs/guide) · [Upstream MIT license](https://github.com/clusterzx/paperless-ai/blob/v4.11.0/LICENSE) · [Report an Umbrel packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
