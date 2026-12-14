# NZBGet on Umbrel

A Usenet downloader that checks, repairs and unpacks files

## First download

1. Open NZBGet from Umbrel. Use the hostname on your local HTTPS certificate, usually `https://umbrel.local:18272`. Trust the Umbrel certificate on your device.
2. Enter `nzbget` and the password shown under **Default credentials** in Umbrel. These credentials protect the web interface and the API.
3. Open **Settings → NEWS-SERVERS → Add Server**. The warning on a new installation means that no news server is configured yet. A Usenet provider account is required.
4. Enter the provider's hostname, TLS port, username and password. Enable encryption, keep certificate verification set to strict and choose a connection count within your plan. Test the connection, select **Save all changes** and reload NZBGet.
5. Under **Downloads**, click **Add** and select an NZB file or paste a link. Check **History** for the result. Only use sources you trust.

You can change the web password in **Settings → SECURITY → ControlPassword**. Keep it nonempty. Umbrel continues to display the initial password. Changes survive restarts and updates. Leave **ControlPort** at `6789` and **AuthorizedIP** empty. Umbrel terminates HTTPS at the app proxy.

## Files and automation

The package requests write access to **Files → Downloads → NZBGet**. The same folder is available inside NZBGet at `/downloads/NZBGet`.

| Subfolder | Purpose |
| --- | --- |
| `completed` | Finished downloads, grouped by category when assigned |
| `intermediate` | Partial downloads and unpacking work |
| `nzb` | Watched inbox for NZB files |

Allow space for both the downloaded archives and the extracted files. Before changing **Folder access**, finish active downloads and move any files you want to keep. Selecting another folder does not copy files. Anyone who can write to the inbox can submit downloads.

To connect another client, use the HTTPS hostname of your Umbrel, port `18272` and the NZBGet credentials. The client must trust your Umbrel certificate. Use a restricted account from **Settings → SECURITY** where supported. For a client that mounts Umbrel's Downloads at `/downloads`, the default completed path is `/downloads/NZBGet/completed`. Configure a remote path mapping if your client uses a different path. Other apps are optional and must be connected manually.

## Backup and maintenance

Stop NZBGet before a manual backup. Copy the private app `data` directory and the selected download folder separately. The app directory contains the configuration, provider credentials, queue, history, extensions and logs. Protect the backup and restore both locations with the original permissions. Keep configuration and extension files private.

The package uses the upstream NZBGet 26.3 image pinned by digest for AMD64 and ARM64. It runs as UID and GID 1000 on its own Docker network. Only Umbrel's app proxy exposes the service. Install updates through Umbrel.

[Source](https://github.com/nzbgetcom/nzbget) · [Release notes](https://github.com/nzbgetcom/nzbget/releases/tag/v26.3) · [Documentation](https://nzbget.com/documentation/) · [License](https://github.com/nzbgetcom/nzbget/blob/v26.3/COPYING)
