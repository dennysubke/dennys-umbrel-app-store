# Gaseous Server on Umbrel

[Gaseous Server](https://github.com/gaseous-project/gaseous-server) catalogs game ROMs and plays supported games in the browser with EmulatorJS. Each player can have a separate account, favorites and save history. Supply your own game files and any required BIOS or firmware. Use files you have permission to use.

## First launch

1. Open Gaseous Server from your Umbrel dashboard. The usual LAN address is https://umbrel.local:5198. Trust the Umbrel certificate on your device. The initial database setup can take several minutes.
2. Keep **Require Umbrel login** enabled. Click **Get Started** and create the first Gaseous administrator with an email address and a unique password. The first person to complete this step controls the server. Keep it on your trusted network.
3. Choose how to match games. **Hasheous** uses ROM hashes to identify titles. Choose **Internet Game Database** with the default Hasheous proxy for artwork and game details without a personal API key. For local identification, select **Local Only** and **None**. The latter turns off automatic metadata retrieval.
4. Choose one of the two ways to add games below. Open **Library** to filter titles by platform or genre. On a supported game, choose a ROM to play. Close the emulator with **Exit Emulator** so it can write the latest cartridge save on supported systems.

## Add games

- **Managed library** — Use **Upload** in the top bar. Gaseous keeps its own copy in the app data. For large disc images or an existing archive, use a folder instead.
- **Existing collection** — Put games in **Files → Downloads → Gaseous** or choose a different **ROM collection** folder in Umbrel app settings. In Gaseous, open **Settings → Libraries → New Library**, give it a name and enter `/roms` as the path. For a single system, you can select its platform. Run **Library Scan** from the background tasks and allow time for indexing. The mounted folder is read-only. Files stay where you put them.

Choosing a different folder in Umbrel replaces the contents visible at `/roms`. It does not move your files. Keep the same relative paths to preserve matches. Rescan after changing the collection. A scan can remove catalog entries for missing files. Keep a backup before changing folders.

## Storage and updates

- `data/gaseous` stores the configuration, data protection keys, managed ROMs, metadata, saves and database dumps. The container uses the version 2 path `/home/gaseous/.gaseous-server`.
- `data/mariadb` stores the MariaDB database, including accounts and the game index. Stop the app before a manual backup and keep both data directories together with your Umbrel recovery information. Secure backups as they contain credentials and personal data. Back up the external ROM folder separately.
- The package is for a fresh installation. If moving from Gaseous 1.x, read the [upstream upgrade instructions](https://github.com/gaseous-project/gaseous-server/releases/tag/v2.0.0) before starting. The version 2 database migration is one-way.

## Integration

Both pinned image indexes support AMD64 and ARM64. Umbrel handles HTTPS and authentication. The server runs as UID and GID 1000 with a read-only root filesystem. It starts the upstream executable directly to avoid recursively changing ownership of stored games. The health check queries the database-backed version endpoint on the configured port 5198.

MariaDB lives on an internal network. Only the application joins both private networks. The server uses a database-specific account and Umbrel derives a separate password for the local database administrator. No application or database port is published directly. Set **TZ** in the Umbrel app settings if you prefer a time zone other than UTC.

The [icon](https://github.com/gaseous-project/gaseous-server/blob/v2.0.0/logo.png) and [interface screenshots](https://github.com/gaseous-project/gaseous-server/tree/v2.0.0/gaseous-server/wwwroot/screenshots) come from the Gaseous project. The store adds a background, browser frame and captions. Third-party artwork and game titles belong to their respective owners. See [LICENSE](LICENSE).

[Adding ROMs](https://github.com/gaseous-project/gaseous-server/wiki/Adding-ROMs) · [Upstream issues](https://github.com/gaseous-project/gaseous-server/issues) · [Umbrel package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
