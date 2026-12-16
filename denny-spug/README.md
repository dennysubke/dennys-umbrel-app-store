# Spug on Umbrel

Spug manages Linux servers over SSH without an agent. This package runs the [OpenSpug 4.1.2 image](https://github.com/openspug/spug/releases/tag/v4.1.2) with MariaDB 10.11.20 on AMD64 and ARM64. It requires umbrelOS 2.0 or later.

## First sign-in

1. Install Spug from Denny’s Umbrel App Store and open it from your dashboard. The first start creates the database and administrator account. Allow a couple of minutes.
2. Use the local HTTPS address provided by Umbrel on port `18288`. Trust your Umbrel’s local certificate on the device you use to sign in.
3. After the Umbrel login, sign in to Spug as `admin` with the app password under **Default credentials**. The language selector offers English and Simplified Chinese.
4. Spug can display a client IP warning when it sees a private address behind the proxy. The built-in web server uses the Umbrel gateway address for both HTTP requests and WebSockets. Spug’s IP binding stays on, but it cannot distinguish clients behind that gateway. Keep the service on a trusted network.
5. Change the Spug password from the account menu before adding any servers. Umbrel continues to show the initial password. Restarting Spug preserves the password you set.
6. Set **TZ** in the app settings on Umbrel before creating scheduled jobs. The default is UTC. Use a time zone such as `Europe/Berlin` for local time with daylight saving.

## Connecting servers

Under **Hosts**, create a group and add a machine you administer. Use an account with only the permissions needed for the work. Spug can store credentials and run commands. Treat its backups as sensitive and restrict access to the console. Installing the app does not enroll the Umbrel host.

The browser terminal, file manager, scheduled jobs, deployments and monitoring use the bundled web interface. Host-to-host file distribution and the **Data Transfer** pipeline step need an SSHFS mount. This package omits the FUSE device, elevated mount privileges and the AppArmor exception. Use the file manager to download and upload individual files instead.

Both the UI and API sit behind Umbrel authentication. External clients and deployment webhooks cannot use a Spug token alone. The server has outbound network access to reach your hosts. MariaDB is on an internal network shared only with Spug. No service publishes a separate host port or mounts the Docker socket.

## Storage and recovery

| Directory under the app data folder | Contents |
| --- | --- |
| `data/spug` | Spug’s persistent files, generated Django secret, migrations, repositories and storage |
| `data/mariadb` | Accounts, host inventory, credentials, configuration and history |

Stop Spug before a manual backup and keep both directories together. Retain the Umbrel recovery information needed to restore the same derived database credentials. Restore both directories from the same backup before starting the app. Use Umbrel to install updates. On each start the upstream image refreshes application code from the pinned image and runs its migrations.

[Documentation](https://ops.spug.cc/en/docs/about-spug/) · [AGPL-3.0 source](https://github.com/openspug/spug/tree/v4.1.2) · [Umbrel installation tests](../.github/workflows/spug.yml) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
