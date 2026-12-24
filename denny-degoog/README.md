# degoog on Umbrel

A search page that combines results from multiple engines

## Run your first search

1. Trust the Umbrel HTTPS certificate on your device. Keep **Require Umbrel login** enabled. Right-click **degoog** in Umbrel and choose **Show default credentials**. Copy the app password.
2. Open [degoog](https://umbrel.local:14444/) from Umbrel. If you renamed your device, use its local hostname. Follow the tour or open the settings gear and enter the app password. No username is required.
3. In **Store → Browse**, select **Engines**. The official extensions repository is already configured. Install at least one web engine. Try **DuckDuckGo** and **Wikipedia** together. Under **Engines**, check that both are enabled.
4. Go back to the search page and try `Northern lights`. Look for source labels under a result. A link found by both engines appears once with both labels.

There are no web search engines on a fresh install. If the catalog is empty, check that Umbrel can reach GitHub and use **Store → Repositories → Refresh all**. When one source stops returning results, check the timing panel and try a different provider. Some providers require an API key or limit automated requests.

## Search from the address bar

Add [OpenSearch](https://umbrel.local:14444/opensearch.xml) in a browser that supports it, or use `https://umbrel.local:14444/search?q=%s` as a custom search URL. Substitute your Umbrel hostname if needed. Open the app and sign in to Umbrel in the same browser first. After your Umbrel session expires, sign in again.

## Privacy and storage

- Your Umbrel sends searches to the engines you enable. Optional autocomplete can send partial queries while you type. The default favicon providers can receive result domains. Review **Favicons** if you prefer to disable those lookups.
- The app password unlocks shared settings and extension installation. Only install extensions from sources you trust. They run in the degoog container and can read its data. Keep the app private.
- Theme and engine choices are per browser. **Save as instance defaults** shares an initial selection with new browsers. The optional indexer can store searches and results on disk. Leave it disabled if you do not want that history.
- Back up the entire `data` folder before reinstalling. It contains the extension catalog, installed code, settings, session tokens and any local index. Protect backups as private data.
- The official image runs on AMD64 and ARM64 as UID and GID 1000. Umbrel manages HTTPS and login on port 14444. Only the proxy can reach the app on its private bridge. No external database, cache server or Docker socket is required.

[User guide](https://degoog-org.github.io/docs/) · [Upstream source](https://github.com/degoog-org/degoog/tree/1.3.0) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
