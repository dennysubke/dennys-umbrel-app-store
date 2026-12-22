# Omoide on Umbrel

[Omoide 1.1.2](https://github.com/EinAeffchen/Omoide/releases/tag/v1.1.2) indexes an existing collection of photos and videos. You can group photos into albums, tag them, mark favorites and search for scenes in pictures or videos. The package uses the upstream CPU image on AMD64 and ARM64 and requires umbrelOS 2.0 or later.

## Connect a folder

1. Put a few photos or videos in a folder in Umbrel Files. Choose a folder that contains only the media you want to make available to Omoide.
2. Open **Omoide’s app settings in Umbrel**, select that folder under **Media library** and save. Wait for the app to restart. Until you grant access, the library is empty.
3. Launch Omoide from Umbrel. The default LAN address is [https://umbrel.local:28405](https://umbrel.local:28405). Trust your Umbrel HTTPS certificate on the device you use. Keep **Require Umbrel login** enabled. Anyone who can open the app can view the entire library and change settings.
4. Choose **Tasks → Scan for New Files**, then open **Images** or **Videos**. Newly copied files can take a minute to become eligible for scanning. To pick up changes regularly, enable **Auto Scan** in **Configuration → Scan**.

The selected folder appears at `/app/media` inside Omoide. Umbrel mounts it read-only. Add, move and delete files in Umbrel Files. Omoide can store favorites, tags and album membership in its database. Actions that try to modify originals or write XMP files cannot write to this folder.

## Search by description

Open **Configuration → Processors**, turn on **Image Embedding Processor** and select **Save configuration**. Run **Tasks → Process Unindexed Media**. After processing, try a query like “snowy mountains above a flower meadow”. If you have indexed items before enabling this processor, choose **Run Image Embeddings** for missing results.

To group faces, turn on **Enable People** under **General** and **Face Processor** under **Processors**. Save, run **Process Unindexed Media** and then **Cluster Persons**. For automatic tags, enable **Auto Tagging** under **Tagging**.

The first scan runs with these features disabled to avoid large model downloads. Enabling them requires internet access to obtain the models. The default multilingual search model alone takes about 1.5 GB of disk space. Processing runs locally and can use substantial CPU and memory. Start with a small collection, especially on a Raspberry Pi.

## Storage and privacy

| Location | Contents |
| --- | --- |
| Folder selected in Umbrel Files | Originals, including subfolders |
| `data/config.yaml` | Library and processing settings |
| `data/database/omoide.db` | SQLite index, favorites, tags and album membership |
| `data/.omoide/` | Generated thumbnails and downloaded models |

Stop Omoide before a manual backup. Copy the full app data directory and back up your original media separately. Reconnect the same folder before scanning after a restore. Revoking folder access prevents further reads of originals. Existing previews and indexed information remain in app data.

Omoide has no separate user accounts. The server runs as UID and GID 1000 on a dedicated network behind Umbrel’s authenticated HTTPS proxy. Only the proxy listens on the LAN. Updates come through the Community Store.

[Source and setup guide](https://github.com/EinAeffchen/Omoide/tree/v1.1.2) · [PolyForm Noncommercial 1.0.0](LICENSE) · [Third-party notices](https://github.com/EinAeffchen/Omoide/blob/v1.1.2/THIRD_PARTY_NOTICES.md) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-omoide) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
