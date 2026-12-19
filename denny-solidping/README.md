# SolidPing on Umbrel

[SolidPing](https://github.com/fclairamb/solidping) runs scheduled checks from your Umbrel. Use it to see whether a service is available, how long it takes to respond and when an incident started. No hosted account is needed.

## Run your first check

1. Install **SolidPing** from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). Open it from your dashboard. A device named `umbrel.local` uses [https://umbrel.local:13046](https://umbrel.local:13046). Trust the Umbrel HTTPS certificate on your device.
2. Sign in as `admin@solidping.io` with the initial app password shown by Umbrel. Choose a new password and keep it in your password manager. You can also replace the email address. Umbrel continues to show the initial credentials after this change.
3. On the welcome screen choose **HTTP**, enter the URL of a service you manage and select **Create check**. For a quick local test use `http://127.0.0.1:4000/api/mgmt/health`. This checks SolidPing itself. A separate monitor is needed to alert you if the entire Umbrel goes offline.
4. Open **Checks** and select the check to see response times and recent results. Use **New Check** for other protocols. Under **Alerting → Integrations**, configure a destination such as ntfy and send a test notification before relying on alerts.

## Network access

- Checks run inside the SolidPing container. For another device, use its LAN address or a DNS name the container can resolve. A name ending in `.local` may only work on devices that support multicast DNS. A check of a login page can succeed even when the underlying application is unavailable. Use an application health endpoint when available.
- Private targets are enabled for home networks. Only give trusted people permission to configure checks. To restrict checks to public addresses, set `SP_EGRESS_ALLOW_PRIVATE` to `false` in the Umbrel app settings. The local test above will then fail by design.
- Keep **Require Umbrel login** enabled. This also protects status pages, the API and incoming callbacks. Creating a public status page in SolidPing does not publish it to the internet. Remote agents, callbacks and heartbeat senders without an Umbrel session cannot use this gateway. Outgoing alerts can reach the destinations you configure.
- The package uses the standard image. It does not include Chromium for browser checks or mount the Docker socket. Ping uses the container’s unprivileged ICMP echo sockets. There is no host networking, raw socket capability or extra published port.

## Data and backups

The single server runs the dashboard, background jobs and check worker. The official multi-platform image is pinned to [0.72.0](https://github.com/fclairamb/solidping/releases/tag/v0.72.0) for AMD64 and ARM64. Its non-root process writes to `data/solidping/` in the app data folder. The dashboard starts empty. The sample checks, daily usage ping and acquisition survey are disabled.

Use Umbrel backups or stop the app before copying the whole data directory. Keep the SQLite database (`solidping.db`), uploads (`files/`) and encryption key (`encryption.key`) together when restoring. Keep a separate protected copy of the key. Losing it makes encrypted credentials unreadable. Anyone with a complete backup has both the database and the key, so protect the backup too.

Adjust measurement retention under **Server → Aggregation**. The default keeps individual results for 24 hours and rolls up older measurements. For the source, docs and reporting issues, see [SolidPing](https://github.com/fclairamb/solidping/tree/v0.72.0), [configuration](https://docs.solidping.io/configuration/) and [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
