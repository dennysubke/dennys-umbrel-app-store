# OvertChat on Umbrel

A private chat workspace for local and hosted AI models

1. Install OvertChat, trust the local HTTPS certificate from your Umbrel settings on your device, and open the app from the dashboard. The default port is `4718`.
2. Open the **OvertChat app logs** in Umbrel and find the `[setup]` line from the `web` service. Paste the one-time code into OvertChat and choose your administrator email and password. Add other accounts under **Settings → Users**.
3. Under **Settings → Models**, add a model provider. For the official Ollama app installed on the same Umbrel, choose **Custom**, use `http://ollama_ollama_1:11434/v1` as the base URL and select a model you have downloaded in Ollama. A hosted provider uses its own API key. OvertChat sends prompts and the files used in a request to the selected provider.

SearXNG supplies web search. To include Wikipedia, Wikidata and OpenStreetMap, set `SEARXNG_CONTACT_URL` to your own contact page or `mailto:` address in the Umbrel app settings. Redis lets a client reconnect to an ongoing reply. For speech, connect a compatible service in **Settings → Services**. For coding agents, pair a Host Connector on the computer that runs your agent under **Settings → Connections**.

The desktop and mobile clients use the same HTTPS server address as the browser. For a custom domain, set **OVERTCHAT_PUBLIC_URL** in the Umbrel app settings to the full HTTPS origin. Configure your reverse proxy to preserve the original Host, support WebSockets and streaming, and connect over HTTPS to Umbrel on port `4718` using its trusted local certificate and local hostname for TLS. The configured origin is also used for share links and connector pairing.

Stop OvertChat before backing up the entire `data/overtchat/` directory, which holds the SQLite database and uploads. Keep the Umbrel recovery information with your private backup so the installation’s authentication secret can be restored. Updates are delivered by the community store.

[OvertChat documentation](https://github.com/yoloyash/overtchat/blob/v0.37.0/docs/deploy.md) · [Desktop and mobile clients](https://overtchat.com/downloads/)
