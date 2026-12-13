# OpenInvento on Umbrel

An inventory manager with QR labels for rooms, boxes and items

## Find your first item

1. Install OpenInvento from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the Umbrel HTTPS certificate on each device and open the app from the dashboard. The usual address is `https://umbrel.local:8991`. Use the hostname shown on your Umbrel.
2. Sign in as **admin** with the password under **Default credentials** in Umbrel. Choose a new password when prompted and save it. Umbrel continues to display the original password. Restarting the app keeps your new credentials.
3. Select **Create an area** and enter a location such as Workshop. Add a shelf or box, then an article. Enter its quantity, enable stock tracking if useful and attach a photo or manual.
4. Open **Code Management**, select the box or article and download the QR labels as a PDF. Scan one on your phone before printing the full sheet. A phone needs access to the same Umbrel address. If you rename the host or change the port, print new labels for QR codes containing the old address.

## Access and sharing

OpenInvento handles authentication so a member can scan a label without needing your Umbrel password. Public registration is disabled. Create accounts under **Settings → Admin settings (instance) → User Management**, then grant access to the relevant inventory under **Inventory Settings**. Keep the service on a trusted network. Optional external integrations may send information to the provider you configure.

The app proxy is the only published entry point. The web service runs as UID and GID 1000 on a dedicated Docker network. It uses a separate Django session cookie because other applications may share the same hostname. The web server allows requests up to 32 MiB. OpenInvento 1.7.0 limits individual images and attachments to 4 MiB.

## Backup and recovery

For a complete instance backup, open **Settings → Admin settings (instance) → Maintenance** and choose **Download backup**. Keep the ZIP private. It contains the database, user records and uploaded files. An individual inventory export provides CSV tables and associated files.

For a manual backup, stop the app in Umbrel and copy the entire `data/openinvento` directory. It contains the SQLite database (`db.sqlite3`) and uploads (`media/`). Keep your Umbrel recovery details safe. Umbrel derives the Django secret from the installation. To restore a directory backup, stop the app, preserve the current directory separately and put the saved directory back with ownership 1000:1000. Start the app and check an existing attachment and a printed label.

## Package details

The [OpenInvento 1.7.0](https://github.com/openinvento/openinvento/releases/tag/v1.7.0) image is pinned by its multi-platform digest for Linux AMD64 and ARM64. Its entrypoint migrates the database, creates the initial account only on an empty installation and starts the web server and daily scheduler. Updates are delivered through the store.

[Documentation](https://openinvento.github.io/docs/) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-openinvento)

The [icon](https://github.com/openinvento/openinvento/blob/v1.7.0/frontend/public/compact_icon.png) and interface in the gallery come from OpenInvento under the [PolyForm Shield License 1.0.0](https://polyformproject.org/licenses/shield/1.0.0/). The screenshots use a sample inventory.
