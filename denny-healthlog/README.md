# HealthLog on Umbrel

A personal health journal for measurements, medication and sleep

Use your Umbrel local HTTPS address. On first registration use the app password shown in Umbrel as the setup token. Choose a separate sign-in password. The first account becomes administrator and registration closes. External clients and callback URLs may not work through Umbrel authentication. Use the browser for local records.

PostgreSQL 18 stores your records in data/postgres. HealthLog writes encrypted database dumps to data/backups. Stop the app before copying both directories and keep an independent encrypted backup of your Umbrel installation, including its original seed. Restore with the same app ID, seed, database major version and file ownership. Without the matching keys the records and dumps may be unreadable. A local dump alone is not disaster recovery.

IP location queries, remote password checks and update polling are disabled. Enabling optional sync or AI features can send sensitive information to third parties. HealthLog does not diagnose or treat medical conditions. Noncommercial use only under the bundled license.
