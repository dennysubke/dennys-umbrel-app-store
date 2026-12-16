# Bambuddy on Umbrel

[Bambuddy](https://bambuddy.cool) manages Bambu Lab 3D printers over your local network. You can also organize projects, files and filament before connecting a printer. This community package uses the [upstream 1.4.0 release](https://github.com/maziggy/bambuddy/releases/tag/v1.4.0) on AMD64 and ARM64.

## First launch

1. Open Bambuddy from the Umbrel dashboard. The usual address is `https://umbrel.local:7913`. Use the hostname shown on your device and trust your Umbrel LAN certificate.
2. On **Bambuddy Setup**, optionally select **Enable Authentication** and create a local administrator. Choose **Complete Setup**. There is no preset password. With the extra login off, anyone you grant access to this app in Umbrel can manage its printers.
3. For full local control, follow the [printer setup guide](https://wiki.bambuddy.cool/getting-started/). Enable **LAN Only Mode** and **Developer Mode** where supported. Switching to LAN-only operation disables Bambu Cloud features on the printer. Check the storage requirements for your model if you plan to archive prints.
4. Open **Printers → Add Printer**. Enter a name, the printer's IP address or hostname, its serial number and its LAN access code. Use **Run diagnostic** to check connectivity. A DHCP reservation keeps the address stable.
5. In Umbrel's app settings, set the server time zone if needed. The default is UTC. For example, use `Europe/Berlin` for Germany.

## Use an existing model collection

Choose a folder under **3D models** in Umbrel's app settings. After the app restarts, select **File Manager → Link External** in Bambuddy, enter a name and use `/models` as the path. Leave read-only access enabled. Choose only files you want to share with Bambuddy users.

This folder is optional. The mount is read-only and the original files stay in their source folder. Back them up separately. You can upload files to Bambuddy's own storage without linking a folder.

## Networking and storage

- Umbrel protects the web interface, API and WebSocket on port 7913. Clients that cannot sign in to Umbrel cannot use this endpoint directly.
- The app connects out to printers on your LAN. Use manual setup because multicast discovery does not cross the container bridge. This package does not publish virtual printer, slicer proxy or file transfer ports. It needs no host network, Docker socket or USB device.
- The SQLite database, archives, uploaded files and generated keys live together under `data/state`. Keep that directory intact when restoring a backup. Treat backups as sensitive because the app stores printer credentials.
- Logs and temporary files, including work files for timelapses, use `data/logs` and `data/tmp`. Umbrel skips those directories in backups. Leave enough free space for large projects and recordings.
- Install updates through Umbrel. For packaging problems, open a [community store issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues). For application issues, see [Bambuddy on GitHub](https://github.com/maziggy/bambuddy/issues).
