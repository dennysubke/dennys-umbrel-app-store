# ChartDB on Umbrel

A visual editor for relational database diagrams

## First login

1. Keep **Require Umbrel login** enabled. Trust the Umbrel certificate and open [ChartDB](https://umbrel.local:6975/) using your usual host name. Sign in through Umbrel. There is no separate ChartDB account or default password.
2. Choose PostgreSQL and **Empty database**. Double-click the diagram title and give it a name. Add two tables and connect a foreign key to the referenced table.
3. To import a schema instead, review the metadata query before running it in your own database client. Paste only the requested schema output, never credentials or production rows.

## Storage and backups

The web server only serves the application. IndexedDB belongs to the exact browser profile, protocol, hostname and port. Use the same address each time. Private browsing, clearing site data or losing your browser profile can erase work. A server backup does **not** back up these diagrams. Export JSON regularly, store copies privately and test importing a copy before moving machines. Anyone using the same browser profile may see its data.

## Limits and troubleshooting

No AI key, external database connection or cloud sync is configured. If a diagram looks missing, check the address and profile before importing a backup. Allow persistent site storage. See the [source](https://github.com/chartdb/chartdb/tree/v1.21.0) and [documentation](https://docs.chartdb.io/).
