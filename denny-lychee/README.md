# Lychee on Umbrel

[Lychee 7.13.2](https://github.com/LycheeOrg/Lychee/releases/tag/v7.13.2) is a self-hosted photo gallery. It runs on AMD64 and ARM64. You can group photos into albums, tag them and display camera details or play a slideshow.

## First use

1. Open Lychee from your Umbrel home screen. Use your Umbrel hostname and trust its local HTTPS certificate. The default LAN address is `https://umbrel.local:18959`. Large libraries may take a few minutes to start.
2. Keep **Require Umbrel login** on. Create the first Lychee administrator account yourself and save its password. Select **Open Lychee** and sign in to Lychee with the account you just created.
3. Create an album and upload a photo. Lychee processes the upload in the background. You can set your time zone in Umbrel's app settings.

Lychee album permissions apply after Umbrel authentication. A link to a public album still requires the Umbrel login when this protection is enabled. Never share your Umbrel password. Review album visibility, downloads and location data before sharing. Outgoing mail, password recovery by email and optional AI services are unconfigured. Features marked as supporter features require a separate subscription.

## Copy existing photos from Umbrel Files

1. In Lychee's **Umbrel app settings**, choose **Import photos** and select a folder containing only photos you want Lychee to read. Save the settings and wait for the app to restart.
2. In Lychee, open the target album. Choose **Import from server**, browse to `/import` and select the folder or a subfolder.
3. Leave deletion, mirroring and symbolic links off. Keep duplicate skipping enabled. Try a small folder first and verify the imported photos before starting a large batch.

The web service and background worker see the selected folder read-only. Adding the folder alone does not start a scan. Imported copies and thumbnails take additional space. You can remove the folder grant after processing finishes. Back up the source separately.

## Storage and maintenance

The package uses the upstream FrankenPHP image, a queue worker from the same image and MariaDB 11.8.10. Only Umbrel's authenticated proxy connects to the private web service. MariaDB has an internal network and no published port. Umbrel derives the application key and database credentials separately for this app.

| Directory under `data/` | Contents |
| --- | --- |
| `uploads/` | Originals, previews and thumbnails |
| `mysql/` | Users, albums, metadata, settings, job queue and cache |
| `tmp/` | Pending uploads and files exchanged with the worker |
| `theme/` | Custom CSS and JavaScript |
| `logs/` | Lychee application logs |

Wait for pending jobs to finish and stop the app before a manual backup. Keep the entire data directory, your Umbrel recovery information and an independent copy of the originals. Restore the database and photo files together. A fresh browser sign-in may be necessary after an update.

[Lychee documentation](https://lycheeorg.dev/docs/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
