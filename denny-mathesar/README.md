# Mathesar on Umbrel

A spreadsheet interface for working with PostgreSQL data

## First login

Leave **Require Umbrel login** enabled. Open [Mathesar](https://umbrel.local:6974/) using your Umbrel local hostname and trust its HTTPS certificate. The hostname is checked, so do not substitute the IP address. The first start initializes PostgreSQL. Create your own administrator username and password and review the optional usage reporting choices. There is no preset Mathesar login.

## Try a database

1. Create a new database on the included server. Choose a sample dataset such as **Library Management** or start with an empty database.
2. Open a schema and select a table. Try a filter before editing a row. Changes apply to the database itself, not a local spreadsheet copy.
3. Check permissions before inviting trusted collaborators. Mathesar accounts and database roles are separate. Do not grant administrative permissions to regular users.

## Backup and recovery

PostgreSQL 17 is on an internal network. It holds both the Mathesar application database and databases created on this server. The web service talks to that server rather than starting an embedded cluster. No external PostgreSQL port is published.

Stop the whole app before copying `data/postgres`, `data/media` and `data/keys` together. Protect the backup and retain the Umbrel recovery material for the derived secrets. Restore to the same PostgreSQL major version with ownership intact. Use database exports for portable copies. External databases need their own backups. Back up before removal or updates.

[Upstream release](https://github.com/mathesar-foundation/mathesar/releases/tag/0.12.0) · [Documentation](https://docs.mathesar.org/)
