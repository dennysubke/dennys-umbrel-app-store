# Montscan for Umbrel

[Montscan 2.1.0](https://github.com/sh4den/Montscan/releases/tag/v2.1.0) names PDFs from the contents of the first page. This package pairs the original Montscan image with a web inbox for Umbrel and a private Ollama service. It runs on 64-bit AMD64 and ARM64 devices with umbrelOS 2.0 or newer.

## First use

1. Open Montscan from your Umbrel dashboard. Keep **Require Umbrel login** enabled. This login protects every document and action in the web inbox.
2. Wait for **Local AI ready**. The first launch needs internet access to download [Qwen3-VL 2B Instruct](https://ollama.com/library/qwen3-vl:2b-instruct) (about 1.9 GB in addition to the container images). An existing model is reused on subsequent starts. Allow at least 8 GB of system RAM for comfortable use. CPU processing can take several minutes per scan, especially on a Raspberry Pi.
3. Drop PDFs into **Inbox** or choose one or more files, up to 64 MiB per file in the browser. The inbox accepts uploads during setup. Montscan starts processing when the model is installed.
4. Open **Documents** to search filenames, sort by date, size or name, correct a suggestion and download the unchanged PDF. Check names before filing. A name starting with `scan_` and a timestamp can mean the model failed or timed out. Delete removes a PDF permanently.
5. To request filenames in another language, set **LANGUAGE** in Montscan’s Umbrel app settings, for example to `German`. It applies to new scans.
6. **OLLAMA_IMAGE_MAX_SIZE** defaults to **auto**. The longest edge is 768 pixels on ARM64 and 1024 on AMD64. If small print is hard to read, try 1280 or 1536. Choose 768 for faster processing. This changes only the image that the model sees. Always check names and dates, even on a clear scan.

## Network scanner

Choose SFTP and wait until the **Scanner** tab says **Listening**. Use these settings on the scanner.

| Setting | Value |
| --- | --- |
| Host | Your Umbrel’s local address or LAN IP |
| Protocol and port | SFTP over TCP, 22240 |
| Username | `scanner` |
| Password | The individual password in Umbrel’s default credentials for Montscan |
| Folder | `/` |
| Output | PDF, with a unique filename for every scan |

Send a complete PDF directly to its final name. Montscan starts when the SFTP client closes the file. Uploading a temporary extension and renaming it later does not trigger processing. Reusing an input filename can replace a pending scan. The SFTP account has access to the scanner staging area, separate from the web inbox and finished documents. Restrict the port to your trusted LAN. Do not forward it on a router.

## Storage and privacy

- The web interface uses the Umbrel proxy on port 8940. The package adds no public Ollama port. Cloud features are disabled. The original Montscan processor sends a rendering of page one to the bundled local model.
- The scanner and browser use separate intake directories under `data/papers`. Montscan moves processed files to `data/papers/documents` and adds a suffix for duplicate output names. On restart remaining SFTP PDFs go to the folder watcher. If a PDF stays pending, check that it opens without a password. For stalled items, download the original before removing it from the queue.
- The persistent SSH key is in `data/keys`. Umbrel can move the app data directory. Only downloadable model files under `data/ollama/models` are excluded from backups. Keep an independent backup before uninstalling.
- The package uses local delivery. Plain FTP, SCP, remote SMB polling and WebDAV delivery are disabled. No host Docker socket or shared home directory is mounted.
- Upstream [Montscan](https://github.com/sh4den/Montscan) and its mark are credited to sh4den. See [LICENSE](LICENSE). The browser interface is part of this community package.

## Verification

The [installation test](../.github/tests/montscan/install.sh) uses disposable native AMD64 and ARM64 Umbrel hosts, a synthetic invoice, the actual Ollama model and an OpenSSH client. It checks login enforcement, both upload paths, byte-identical downloads, filename edits, mobile layout, host key continuity and persistence after stopping and starting the app.
