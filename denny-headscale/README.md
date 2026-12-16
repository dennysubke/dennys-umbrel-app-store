# Headscale on Umbrel

Use Headplane to manage a private network of Tailscale clients. Installing the control server does not join Umbrel itself to the network. Install a Tailscale client on each machine you want to connect.

| Purpose | Address | Access |
| --- | --- | --- |
| Headplane dashboard | `https://umbrel.local:37071/admin/machines` | Open through Umbrel. Use the actual hostname of your Umbrel. |
| Tailscale control server | `http://<Umbrel LAN IP>:37070` | Trusted LAN testing only. Use a dedicated HTTPS domain for production. |
| Health check | `http://<Umbrel LAN IP>:37070/health` | A healthy server returns HTTP 200. |

## Connect your first device

1. Open **Headscale** from the Umbrel dashboard. Trust the local Umbrel certificate on your computer. When the browser asks for credentials, enter `admin` and the generated password shown in the app details. Keep Umbrel authentication enabled.
2. In **Users → Add user**, choose a username such as `alex` and confirm. This creates a device owner. The dashboard administrator is a separate account.
3. In **Machines → Add Device**, choose **Generate Pre-auth Key**, then **Create pre-auth key**. Select the owner. Choose a short lifetime, leave **Reusable** off and confirm.
4. Copy the command shown once by Headplane to the device running Tailscale 1.80 or later. Treat the key as a password. For an interactive Linux login without a pre-auth key, run the following command and paste the returned registration URL into **Machines → Add Device → Register Machine Key**. Select the owner and confirm.

   ```sh
   sudo tailscale up --login-server=https://vpn.example.org
   ```

5. Check **Machines** for the device and its assigned address. Connect another device and try `tailscale ping <peer-address>`. Review **Access Control** before inviting others. Without a restrictive policy, devices can reach each other by default.

For [Android](https://headscale.net/stable/usage/connect/android/), [Apple](https://headscale.net/stable/usage/connect/apple/) and [Windows](https://headscale.net/stable/usage/connect/windows/) clients, follow the platform instructions for a custom control server. Use the control server address without a dashboard path.

## Use your own domain

Set up a dedicated domain with a trusted TLS certificate on TCP 443. Forward it to the Umbrel LAN IP on TCP 37070. The proxy must carry the HTTP/1.1 POST upgrade on `/ts2021` with `Upgrade: tailscale-control-protocol`. A browser sign-in page in this path prevents enrollment. Headscale documents Cloudflare Proxy and Cloudflare Tunnel as unsupported for this protocol.

For example, on a separate Caddy reverse proxy, replace the name and LAN address in this configuration.

```caddyfile
vpn.example.org {
    reverse_proxy 192.168.1.25:37070
}
```

Set **HEADSCALE_SERVER_URL** in the Umbrel app settings to `https://vpn.example.org`, without a trailing slash. Save and restart. Headscale and the enrollment instructions in Headplane use the same value. Use a domain separate from the MagicDNS suffix. Check `https://vpn.example.org/health` and enroll a device to verify the upgrade path.

Keep port 37071 private. Never forward the dashboard or the raw HTTP port directly to the internet. This package uses Tailscale's public DERP map for relays and disables embedded DERP by default. It requires internet access to retrieve the map. See [Headscale requirements](https://headscale.net/stable/setup/requirements/) and [reverse proxy notes](https://headscale.net/stable/ref/integration/reverse-proxy/).

## Update from 0.26.1

**Stop and back up the entire app directory before updating.** Include `config/`, `lib/` and `data/`. Keep the backup private. Allow space for a second copy of the database and internet access to fetch the migration images. Update in place through Umbrel. Uninstalling removes app data.

- The updater copies the original SQLite database, WAL files and Noise private key to a staging directory. It runs the upstream 0.27.1, 0.28.0 and 0.29.8 configuration and database migrations in order, offline on that copy. The copy becomes `data/current/` only on success. The old `lib/` remains untouched. Later starts use the migrated copy.
- A custom `server_url` in `config/config.yaml` remains the default unless overridden in Umbrel. The old stock address is replaced by the LAN address when available. Reserve the LAN IP if clients depend on it. There is no need to edit `exports.sh`.
- Old `/web` and `/admin` bookmarks on 37070 show directions to the new dashboard. Open the app in Umbrel and update your bookmarks. The client port does not expose the HTTP management API, Swagger, metrics or the dashboard. External integrations that called the old admin API must be reviewed.
- A blank file policy becomes a database policy editable in Headplane. An existing explicit policy file remains in file mode. Review tags before updating. From 0.28, tags can own a device in place of a user. See [0.28 changes](https://github.com/juanfont/headscale/releases/tag/v0.28.0) and the [upgrade guide](https://headscale.net/stable/setup/upgrade/).
- The automated migration supports the packaged SQLite and Noise key paths. Before updating a customized instance, move built-in TLS to your reverse proxy and migrate an enabled `randomize_client_port` to `randomizeClientPort` in the policy. Keep custom files readable by UID 1000. PostgreSQL and custom database layouts need a separate migration.

## Storage and recovery

| Path inside the app directory | Contents |
| --- | --- |
| `config/config.yaml` | Source configuration. Edit with the app stopped. |
| `data/current/` | Live SQLite files, server identity and persistent Headscale state |
| `data/headplane/` | Headplane database |
| `data/runtime/`, `data/socket/`, `data/secret/` | Generated configuration, local CLI socket and private dashboard credential |
| `lib/` | Pre-upgrade files, when present |

Keep the SQLite files and matching Noise key together. To roll back, stop the app and restore the **complete matching pre-update package and data backup**. Never start an old binary on the upgraded database. If preparation fails, check the Umbrel app logs for the reported configuration or download issue, correct the source and retry. Do not remove the original files.

Headplane listens only on loopback alongside the gateway. The generated API key stays on the server. A full app stop and start replaces that key and retires the previous one. If the key expires after a year of continuous uptime, restart the app from Umbrel. The browser may cache the dashboard credentials until the session closes.

For local diagnostics on the Umbrel host, run the following read-only checks.

```sh
sudo docker exec denny-headscale_headscale_1 /ko-app/headscale health
sudo docker exec denny-headscale_headscale_1 /ko-app/headscale nodes list
```

The [package tests](../.github/workflows/headscale.yml) exercise installation, an in-place update from 0.26.1, browser authentication, Tailscale enrollment and restart on AMD64 and ARM64. The app combines [Headscale](https://github.com/juanfont/headscale) with [Headplane](https://github.com/tale/headplane). Thanks to starfreck and dennysubke for the original community package.
