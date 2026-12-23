# Piwigo on Umbrel

A photo gallery with private albums, tags and batch editing

## Get started

1. Trust the Umbrel HTTPS certificate on your device. Launch Piwigo from Umbrel and keep **Require Umbrel login** enabled. The default local address is `https://umbrel.local:18961`.
2. Sign in as **admin** using the initial password shown by Umbrel. Piwigo is already installed. Open **Profile** to change the password and replace `admin@piwigo.invalid` with your own address. Save the new password. Umbrel continues to display the original one.
3. Choose **Administration → Photos → Add** and create an album. Upload a few photos, then open the gallery. To assign a tag to many photos, use **Photos → Batch Manager**.
4. New albums are private by default. Use **Albums → Manage** to edit album permissions. You can set your time zone in Umbrel's app settings. The default is UTC.

Guests cannot browse the gallery and self-registration starts disabled. Umbrel authentication also covers photo links, thumbnails and API requests. An external client may require a browser session. Keep the proxy enabled and avoid sharing your Umbrel password. Email delivery, including password resets, requires a separately configured SMTP server.

## Use existing photos in Umbrel Files

1. Choose a dedicated folder under **Photo library** in Piwigo's Umbrel app settings. Save the change and let Piwigo restart. This step is optional. Regular uploads work without a folder grant.
2. In **Administration → Tools → Synchronize**, select **directories + files**. Leave **Search in sub-albums** and the simulation option checked. Run **Synchronize** and review the proposed additions, removals and filename errors.
3. If the results look right, clear **only perform a simulation** and synchronize again. Open the **Library** album. Repeat the scan after adding files to the folder.

Piwigo reads the selected folder at `/photos` through `galleries/Library`. It stores thumbnails and metadata locally. Use Umbrel Files to manage these originals. Spaces, accented letters, digits, parentheses, brackets, hyphens, underscores and periods are supported. Avoid symbolic links and special characters in the selected folder. Never run a live synchronization while the source drive is missing. Piwigo may remove missing photos and their album associations from its catalog.

## Storage and updates

| Location | Contents |
| --- | --- |
| `data/piwigo/upload` | Originals uploaded through Piwigo |
| `data/piwigo/local` | Gallery and database configuration |
| `data/piwigo/_data` | Previews, cache, logs and compiled templates |
| `data/piwigo/plugins` and `data/piwigo/themes` | Installed extensions and themes |
| `data/mysql` | MariaDB data, including accounts, albums, tags and permissions |
| Selected Umbrel Files folder | External originals, backed up separately |

Use Umbrel backups. For a manual copy, stop the app first and preserve the entire data directory, your originals and Umbrel recovery information. Restore the gallery and database from the same point in time. Keep a separate copy of your photos. Reconnect any external library before scanning it.

Install core updates through the Community Store. The package uses the [official Piwigo image](https://github.com/Piwigo/piwigo-docker) and MariaDB 11.8.10 on AMD64 and ARM64. The included startup script runs the bundled installer once, then starts nginx and PHP-FPM as UID 1000. MariaDB is reachable only over an internal network. Neither service publishes a host port. Use only extensions you trust. Extensions run with the app's access to photos and settings.

[Piwigo 16.5.0](https://piwigo.org/release-16.5.0) · [Documentation](https://doc.piwigo.org/) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
