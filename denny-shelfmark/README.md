# Shelfmark on Umbrel

[Shelfmark](https://github.com/calibrain/shelfmark/tree/v1.8.0) brings ebook and audiobook searches, requests and delivery into one web app. This community package uses the full upstream 1.8.0 image with a pinned multi-platform digest for Linux AMD64 and ARM64.

## First launch

1. Open Shelfmark from your Umbrel dashboard over HTTPS. After Umbrel login, sign in to Shelfmark as `admin` with the app password shown by Umbrel. You can change this password in Shelfmark. The initial password will no longer work after you change it.
2. In the setup wizard, select **Universal**. Choose **Open Library** or **DNB** for a catalog search without an API key. DNB is a good starting point for German editions. You can finish setup without selecting a release source.
3. Search by title or author. Metadata providers receive your searches. A catalog entry describes a book. File delivery requires a source you configure separately. Use only material you are entitled to access.
4. Add reader accounts under **Settings → Users & Requests**. Readers can request books and audiobooks. Review them under **Activity** and adjust the rules in Settings. Local login is required for requests. Umbrel also protects access to the app, so use reader accounts on authorized devices and keep your Umbrel credentials private.

## Files and integrations

| In Shelfmark | Default location | Access |
| --- | --- | --- |
| `/config` | Private app data under `data/config` | Settings, database, cache and session key |
| `/books` | Umbrel Files → Downloads → Shelfmark → Books | Read and write |
| `/audiobooks` | Umbrel Files → Downloads → Shelfmark → Audiobooks | Read and write |
| `/downloads` | Disconnected by default | Read only when you choose a folder |

Use the app settings in Umbrel to choose different output folders or change the time zone. Leave the paths inside Shelfmark unchanged. Changing a folder in Umbrel does not move earlier files. Back up the private app data and your media separately.

- **Download client** — Connect only its completed book downloads under **Completed downloads**. If the client reports `/data/finished/books` and you selected that exact folder, map it to `/downloads` under **Settings → Advanced → Remote Path Mappings**. Use copy mode. Shelfmark cannot remove or change files in the read-only folder.
- **Library import** — A dedicated import folder such as Grimmory’s BookDrop can serve as the Books destination. Importers may move or delete files they process. Do not select the root of a managed Calibre library as an inbox.
- **Other services** — Use a reachable LAN address and the service’s own credentials. Shelfmark runs on a separate container network. Other apps’ Docker names and Umbrel browser sessions are unavailable to it.
- **Direct downloads** — Optional and off by default. Allow at least 2 GB of available RAM when using the bundled browser. This package runs as UID/GID 1000 with all Linux capabilities dropped. It does not configure a VPN or Tor for outgoing traffic.

A one-time setup service uses Shelfmark’s own account and settings functions to create the local administrator. It has no network access. Only the setup service receives the initial password. Restarts preserve password and policy changes.

The web service listens on port 8084 internally. Only Umbrel’s authenticated app proxy is exposed on port 13036. For live progress, a reverse proxy in front of Umbrel must pass WebSocket upgrades and preserve the original host and scheme.

## References

[Upstream documentation](https://github.com/calibrain/shelfmark/tree/v1.8.0/docs) · [Volume setup](https://github.com/calibrain/shelfmark/blob/v1.8.0/docs/configuration.md) · [Container build](https://github.com/calibrain/shelfmark/actions/runs/46600445813) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Shelfmark, its logo and the original UI screenshots are from [CaliBrain’s project](https://github.com/calibrain/shelfmark/tree/v1.8.0) under the [MIT license](LICENSE).
