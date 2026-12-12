# TeamPass on Umbrel

A shared password manager with folder permissions for teams

[TeamPass 3.2.4.8](https://github.com/nilsteampassnet/TeamPass/releases/tag/3.2.4.8) runs on 64-bit AMD64 and ARM64 devices. This package uses the official TeamPass and MariaDB 11.8.10 images. Umbrel provides HTTPS on port 8961.

## Set up the vault

1. Install TeamPass from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate and open the app from the dashboard, typically at `https://umbrel.local:8961`. Complete setup before granting anyone else access to the app in Umbrel.
2. Select **Continue**, then use **Start** and **Continue** for each step. Leave the paths, HTTPS address and database fields as shown. Umbrel supplies the database password on the server. The masked value in the form is a placeholder.
3. Enter your name, email and a unique administrator password. Let the wizard create the tables and finish all final tasks. Keep this browser tab open through the permission review. The image already runs the scheduler once a minute, so no host cron job is needed.
4. Review the [container permissions](https://github.com/nilsteampassnet/TeamPass/blob/3.2.4.8/docs/install/docker.md#volumes-and-file-ownership). The official image uses the `nginx` account for PHP and links its configuration to persistent storage. The key directory should be private to that account and the key file should have mode `0600`. After reviewing the container layout, acknowledge the manual review and choose **Finalize setup**. If the wizard reports blocking problems, resolve them before proceeding.
5. When prompted to remove the installer, **restart TeamPass once in Umbrel**. The official image checks the installed database version and removes the installer. Reopen the app and sign in as `admin` with the password you chose.

## Give the team access

- Under **Operations → Backups → Recovery Package**, create a passphrase-protected recovery package. Store it offline and keep the passphrase separately.
- Use **Access → Folders**, **Roles** and **Users** to create shared folders, assign read or write permissions and give each person an account. Create a regular account for your own daily password use. Set up email delivery before relying on invitations or password resets.
- When ready, open **Configuration → Options → System settings & maintenance**. Switch **Enable maintenance mode (disable user login)** to **No**. TeamPass enables this setting on new installations.
- Give teammates the same local HTTPS address and help them trust Umbrel’s certificate. They sign in with their own TeamPass accounts. Keep your Umbrel password private. Enable multi-factor authentication in TeamPass.

Umbrel protects the installer and recovery pages. Anyone who can reach the app on your network can open the TeamPass login page. Keep the service on a trusted network. MariaDB is on an internal Docker network with no published port.

## Backups and updates

Under **Operations → Backups → On the fly**, select **Include documents** for a backup that includes attachments. Download the encrypted archive, record its key securely and test recovery. A Recovery Package contains key material and settings. You also need a matching backup of the data. Keep these in separate protected locations away from the server.

To restore a backup on the same instance, first make a separate copy of the current data. Restoring replaces the vault. Choose **Prepare restore** in TeamPass and follow the prompts to sign out. The import requires shell access. Run the generated PHP command inside `denny-teampass_web_1` as `nginx` from `/var/www/html`. Keep the temporary authorization token private. Check the restored entries, attachments and permissions before switching off maintenance mode and enabling backup schedules again.

If you lost the original master key or are rebuilding on a fresh instance, follow the [Docker disaster recovery procedure](https://github.com/nilsteampassnet/TeamPass/blob/3.2.4.8/docs/install/disaster-recovery.md#official-docker-image) before running the normal setup wizard. The Compose service in this package is called `web`.

Before an update, stop TeamPass and make a protected backup of the entire Umbrel app data directory. Retain the original Umbrel recovery material. Restoring to a different Umbrel seed changes the derived database credentials. Restore data and configuration from the same point in time.

| App data directory | Contents |
| --- | --- |
| `data/mariadb` | Vault database and access history |
| `data/secrets`, `data/config`, `data/sk` | Master key, application and CSRF settings, legacy key storage |
| `data/upload`, `data/files`, `data/avatars` | Attachments, generated files and avatars |
| `data/onthefly`, `data/backups` | Manual and scheduled server backups |
| `data/logs`, `data/recovery` | Runtime logs and recovery state |

If a previously configured vault appears uninitialized, stop the app and verify the database, configuration and master key before taking further action. The package refuses a fresh setup when it detects existing vault tables, a key or CSRF settings without the matching configuration. Never rerun setup over an existing vault.

[Docker guide](https://github.com/nilsteampassnet/TeamPass/blob/3.2.4.8/docs/install/docker.md) · [Backup guide](https://github.com/nilsteampassnet/TeamPass/blob/3.2.4.8/docs/features/backups.md) · [Report a package issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

## Gallery

The [store gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-teampass) uses the [TeamPass app icon](https://github.com/nilsteampassnet/TeamPass/blob/3.2.4.8/public/assets/images/teampass-pwa.png) and the project’s example views of [folders](https://teampass.net/images/portfolio/tp3_sw_1.png), [password checks](https://teampass.net/images/portfolio/tp3_sw_11.png) and [users](https://teampass.net/images/portfolio/tp3_sw_7.png). A new vault starts empty.
