# Receipt Wrangler on Umbrel

A receipt organizer for tracking expenses and splitting bills

[Receipt Wrangler 7.4.1](https://github.com/Receipt-Wrangler/receipt-wrangler/releases/tag/v7.4.1) runs on Linux AMD64 and ARM64. Find it in **Finance** in Denny's Umbrel App Store. The package uses the [upstream web and API image](https://github.com/Receipt-Wrangler/receipt-wrangler/actions/runs/51356826820/job/158673715445) and includes PostgreSQL and Redis.

## Getting started

1. Install Receipt Wrangler and open it from your Umbrel home screen. Follow Umbrel's instructions for trusting its local HTTPS certificate if prompted. The default local address is `https://umbrel.local:18532`.
2. Complete the Umbrel login, then sign in to Receipt Wrangler as **admin** with the initial password shown in Umbrel's app details. To choose another password, open the avatar menu and manage users. After changing it, use your new password even if Umbrel still displays the initial one.
3. In **My Receipts**, add a purchase, enter its date and amount, then attach the original receipt. Use tags for recurring expenses. For shared purchases, create a group, add members and assign items to the people sharing the cost.

Keep **Require Umbrel login** enabled. This package is intended for web browsers. The Umbrel login page can prevent direct access from the companion mobile app, API clients and MCP integrations. No service publishes a separate host port.

## Optional automation

Manual entry, attachments and dashboards work without an AI account. For Quick Scan, Magic Fill or automatic email processing, configure a compatible model in [System Settings](https://receiptwrangler.io/docs/concepts/system-settings/receipt-processing-settings/). Select the processing profile in the system settings. An IMAP mailbox is also required for automatic email import.

A remote provider may receive the contents of receipts and charge for requests. Review the provider's handling of your data before enabling it. For local processing, use a compatible endpoint reachable from the app. A localhost URL in the container refers to Receipt Wrangler itself.

## Storage and recovery

| App data directory | Contents |
| --- | --- |
| `data/receipts` | Original files and the first-run marker |
| `data/postgres` | Users, groups, receipts, settings and file metadata |
| `data/redis` | Background jobs and queue state |
| `data/logs` | Application logs |

Back up the complete app with Umbrel. For a manual snapshot, stop the app before copying these directories together, including hidden files. Protect backups like the originals. Keep the Umbrel recovery material that reproduces the app secrets. Restoring files alone to a different seed can leave PostgreSQL credentials mismatched and saved mail or AI settings unreadable. Restore a matching set with the same database major version before restarting.

## Packaging

The package starts the unmodified API and secures the first administrator through its local password endpoint before starting nginx. The launcher preserves the upstream nginx routes and request limits, listens internally on 8080 and sets secure cookie flags behind Umbrel HTTPS. Each service runs as UID 1000 with a read-only root filesystem, no Linux capabilities and no privilege escalation. Only the proxy joins Umbrel's shared network. The database and job queue use the internal backend network and separate credentials.

See [the installation checks](../.github/tests/receipt-wrangler) for the disposable Umbrel setup and synthetic example receipts. The gallery illustrates a populated instance. An actual installation starts with no purchases.

[Upstream documentation](https://receiptwrangler.io/docs/getting-started/installation/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [License](LICENSE) · [Attribution](NOTICE)
