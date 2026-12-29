# AdGuard Home Sync on Umbrel

A one-way sync tool for AdGuard Home instances

Requires two reachable AdGuard Home APIs. Stop the app before editing `data/config/adguardhome-sync.yaml`. Under `origin` and `replica`, replace the URLs and add `username` and `password` if required. Use trusted HTTPS endpoints. Never include secrets in URLs. Keep API port 8080 and Umbrel authentication enabled. The dashboard is not a setup wizard.

Back up both servers separately. A sync may remove unmatched entries on the replica. Review the direction and feature flags, test manually, then optionally set `cron`. Protect backups of `data/config`. No AdGuard Home instance, DNS port or host networking is included.
