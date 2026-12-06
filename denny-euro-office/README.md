# Euro-Office on Umbrel

Euro-Office Document Server provides the browser editors for the official Nextcloud app. Open a shared file to edit it together. Nextcloud owns the originals, permissions and file versions.

## Open your first document

1. Install Nextcloud from the official Umbrel App Store and complete its first start. Install Euro-Office from Denny’s Community Store. The Document Server and its PostgreSQL image run natively on AMD64 and ARM64.
2. Trust the Umbrel HTTPS certificate on the device you use to edit. Open **Euro-Office → Open Nextcloud Files** and sign in to Nextcloud.
3. In **Files**, upload a DOCX, XLSX or PPTX file, or create one from the **New** menu. Open the file to edit. If another office editor is also enabled, use the file’s **Open with** menu to select Nextcloud Office (Euro-Office).

Installation enables the official `eurooffice` connector and configures a fresh connection. An existing Euro-Office server address is preserved. The upstream example editor is disabled. Plan for at least 4 GB of RAM and 10 GB of free storage for the Document Server in addition to Nextcloud and umbrelOS. On a Raspberry Pi use 64-bit umbrelOS.

## Set up the connector manually

If Nextcloud was still initializing, its App Store was unreachable, or you already configured a different Document Server, sign in as a Nextcloud administrator. Enable **Nextcloud Office** (app ID **eurooffice**) under **Apps**. Open its administration settings and enter the following values. The Euro-Office tile shows the public address for your Umbrel.

| Nextcloud setting | Value on the same Umbrel |
| --- | --- |
| Document Server address | `https://<your-umbrel-hostname>.local:9981/` |
| Secret key | The password shown in the Euro-Office app details in Umbrel |
| Authorization header (advanced) | `AuthorizationJwt` |
| Document Server address for internal requests | `http://denny-euro-office-docs/` |
| Nextcloud address for internal requests from the Document Server | `http://nextcloud_web_1/` |

Save the settings and open a file from Nextcloud. To run the connector’s health, token and conversion checks from the Umbrel terminal, use `sudo docker exec --user www-data nextcloud_web_1 php occ eurooffice:documentserver --check`.

For access from outside your home, publish both Nextcloud and the editor on HTTPS hostnames reachable by your users. Forward WebSocket upgrades to the editor. Set the public Document Server address to the editor’s external HTTPS URL. The two internal addresses above still apply when the apps share your Umbrel.

## Storage and updates

Close active editors before an upgrade or backup so the last session can save to Nextcloud. Back up Nextcloud for your documents. Keep the Euro-Office data directory for its database, editing cache, private server state, queue and logs. Umbrel derives the signing key for this installation, and the connector stores its copy as a sensitive setting.

The container is the [Euro-Office community build](https://github.com/Euro-Office/DocumentServer/releases/tag/v9.3.8). The [Nextcloud connector](https://apps.nextcloud.com/apps/eurooffice) follows the Nextcloud app update mechanism.
