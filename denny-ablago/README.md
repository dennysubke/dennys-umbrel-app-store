# Ablago on Umbrel

[Ablago](https://ablago.app) keeps related documents, contacts and deadlines together. For example, open an electricity contract to see the supplier, the latest invoice and the date you can switch plans. Text recognition also makes the contents of scanned PDFs searchable.

## First launch

1. Install **Ablago** from Denny’s Umbrel App Store. Open it from the home screen and trust your Umbrel’s local HTTPS certificate. The usual address is `https://umbrel.local:18478`.
2. In Umbrel, open **Ablago → Settings → Advanced → View logs**. Find **Einrichtungscode für Ablago** and copy the code in the form `XXXX-XXXX-XXXX`. Keep it private. If the line has scrolled out of view, restart the unconfigured app and reopen its logs.
3. Choose your language in Ablago. Enter the code, give your household or business a name and create an administrator account with a separate password. PostgreSQL is already connected. Ablago retires the code after setup.
4. Save the emergency sheet somewhere safe away from the device. Configure an encrypted backup and try a test restore before relying on your archive.

Umbrel login protects the setup wizard, the interface and the API. Anyone using the app needs access through Umbrel as well as an Ablago account. On a shared Umbrel, grant each member access individually. Keep the owner password private.

## Videos and support

The Ablago team answers questions and bug reports in **English and German** on [GitHub Issues](https://github.com/motom001/dms/issues). Please leave out private documents, setup codes and recovery information.

The developer hosts short guides in [English](https://cdn.ablago.app/en/) and [German](https://cdn.ablago.app/).

| English | Deutsch | Length |
| --- | --- | ---: |
| [Set up Ablago](https://cdn.ablago.app/en/#einrichten) | [Ablago einrichten](https://cdn.ablago.app/#einrichten) | 2:26 |
| [Install a package](https://cdn.ablago.app/en/#paket-installieren) | [Ein Paket installieren](https://cdn.ablago.app/#paket-installieren) | 1:34 |
| [File new mail](https://cdn.ablago.app/en/#neue-post-ablegen) | [Neue Post ablegen](https://cdn.ablago.app/#neue-post-ablegen) | 0:40 |
| [Search for car documents](https://cdn.ablago.app/en/#fahrzeug-mappe) | [Alles zum Auto finden](https://cdn.ablago.app/#fahrzeug-mappe) | 0:56 |

## Scan into Umbrel Files

Browser uploads work without granting access to Files. To import from a scanner, choose a dedicated writable folder in **Ablago → Settings → Folder access** on Umbrel. Ablago creates **Ablago-Inbox** inside it. If you selected **Home/Scans**, point the scanner at **Home/Scans/Ablago-Inbox**. Files next to that subfolder stay outside the import.

Ablago waits for a file to stop changing before importing it as new mail. A fresh setup moves the original into **erledigt** inside the inbox. These copies use additional space and remain readable to anyone with access to that folder. Review the action under **Werkbank → Eingangsordner** before using a restored configuration, which may delete the source after import. Disconnect the folder in Umbrel to stop folder imports.

## Data and recovery

The [upstream all-in-one image](https://github.com/motom001/dms/tree/v0.352.0/deploy/komplett) includes PostgreSQL 18 and runs on AMD64 and ARM64. Its startup script prepares permissions, then runs the application, document tools and database under separate accounts. PostgreSQL listens inside the container. A 60-second stop window lets both processes shut down cleanly.

| App data directory | Contents |
| --- | --- |
| `data/files` | Documents and their versions |
| `data/geheim` | Private keys and the temporary setup code |
| `data/postgres` | Database, accounts, settings and reminders |
| `data/sicherung` | Ablago backup files and their metadata |

Use **Werkbank → Sicherung** to download an encrypted backup. Keep a second copy off the device and store the emergency sheet separately. For a full filesystem copy, stop the app first and preserve all four directories together with their ownership and permissions. Back up the scanner folder separately. Download unencrypted exports promptly as they are temporary.

For migration, use the restore option in the setup wizard and follow the [recovery instructions](https://help.ablago.app/admin/aktuell/wiederherstellen/). This package uses its own data directory. It does not import data automatically from the [developer’s community store](https://github.com/motom001/dms-appstore).

## Updates

This package follows the developer’s `:stabil` channel. Each update pins a specific image digest, so restarting Ablago keeps the same version. The [store checks](https://github.com/dennysubke/dennys-umbrel-app-store/actions/workflows/ablago.yml) compare that digest with the stable channel and the numbered release every week and on package changes. Install reviewed updates through Umbrel.

## Links

- [Ablago manual](https://help.ablago.app/) and [scanner settings](https://help.ablago.app/admin/aktuell/eingangsordner/)
- [Upstream source and releases](https://github.com/motom001/dms/releases) by motom001
- [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-ablago) with the original mark and demo views from the [Ablago App Store](https://github.com/motom001/dms-appstore/tree/cc386b51d822ad71062ec9fbed6c2b2a54ff4d9b/Apps/DMS)
