# Videola on Umbrel

[Videola](https://videola.app/) is a video editor that runs in your browser. Trim clips, animate titles, grade footage and mix tracks. Your browser decodes the clips and renders the output. The Umbrel host serves the editor and handles optional tasks such as importing a video from a link.

## Start an edit

1. Install **Videola** from Denny’s Umbrel Community Store. Open it from your dashboard over HTTPS, usually at `https://umbrel.local:18499`. Trust the local Umbrel certificate on your editing device.
2. Use a current desktop version of Chrome or Edge with graphics acceleration enabled. WebCodecs and browser storage need a secure context. Sign in to Umbrel as usual. Local editing needs no Videola account or server token.
3. Choose **Import media**, pick your clips and press **+** beside each one to add it to the timeline. Select a clip to trim it or browse effects. Use **Save** for an editable `.videola` project and **Export** for a finished video.
4. Check the codec notices before exporting. If your browser cannot encode H.264 or AAC, try WebM with VP9 and Opus. Play back your file to check the picture and sound.

## Where your work lives

| Data | Location | What to keep |
| --- | --- | --- |
| Browser recovery data and preview proxies | Site storage on the editing device | Save a separate project file before clearing site data, changing browser profiles or switching devices. |
| Saved edits and exports | The file or download location you choose | Keep the `.videola` archive, original media and exported videos on another drive. |
| Projects saved through the server API, media files and publishing destinations | `data/videola` on Umbrel, mounted at `/data` | Back up this directory. Protect the backup because it may contain channel credentials. |
| Temporary downloads and cache | `data/tmp`, mounted at `/tmp` | Excluded from backups. Leave room for the audio, video and merged file during downloads. |

An Umbrel backup covers the server files. Save browser projects separately. For a manual server backup or restore, stop Videola in Umbrel and preserve the ownership of `data/videola` (UID and GID 1000). A project open in the API remains in memory until a client explicitly saves it.

## Optional server features

For **Import media → From a link**, copy the app password shown in Umbrel for Videola into **Token** and select **Connect**. Use the same token under **File → Publishing destinations** and leave the server address empty for this installation. Never enter your Umbrel account password here.

The editor stores the token in this browser profile. Anyone who has it can access the projects on the server. Use trusted devices and only import media you have permission to use. Fetching a link contacts the source from your Umbrel. Publishing sends the export to the destination you choose. This package includes no third-party service keys.

Under **Videola → Settings** in Umbrel, you can adjust the per-download limit in bytes (512 MiB by default) and the language used for generated names (English or German). The editor has a separate language switch. A large import can also hit browser memory or file limits.

## Automation

The editor, link downloads and publishing require Umbrel login by default. For scripts, the health, schema and project routes accept the Videola password as a bearer token without an Umbrel session. Keep the service on a trusted network. For example, on a machine that trusts the Umbrel certificate, this Bash command checks the server without saving the token in shell history.

```bash
read -rsp 'Videola app password ' token
echo
curl --fail --silent --show-error -H "Authorization: Bearer $token" https://umbrel.local:18499/api/health
unset token
```

Use `PUT /api/projects/<id>/file` with a relative path to save an API project on Umbrel. To work on it in the browser, download the archive from `GET /api/projects/<id>/file` and open that file in the editor.

The bundled MCP server uses standard input and output. A trusted administrator can run the following command on the host for a local MCP client. It starts a separate process with access to the same storage. Never give an untrusted client Docker access. Avoid writing to the same project from two clients at once.

```sh
sudo docker exec -i denny-videola_web_1 node /app/mcp.mjs
```

## Package details

The [upstream v1.0.9 source](https://github.com/fgilde/videola/tree/v1.0.9) is distributed under GPL-3.0. The official multi-platform image is pinned by digest for Linux AMD64 and ARM64. Its own authenticated health check runs on internal port 7331. The service runs as UID 1000 on a dedicated network with a read-only root filesystem, no Linux capabilities and no directly published host port.

[Editor guide](https://videola.app/guide/getting-started) · [API and MCP](https://github.com/fgilde/videola/blob/v1.0.9/apps/docs/guide/api-and-mcp.md) · [Upstream issues](https://github.com/fgilde/videola/issues) · [Umbrel packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
