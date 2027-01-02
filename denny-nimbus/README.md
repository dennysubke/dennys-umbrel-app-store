# Nimbus on Umbrel

A home dashboard for service links, widgets and status checks

## First login

1. Install Nimbus and leave **Require Umbrel login** on. Trust your Umbrel HTTPS certificate. Open [Nimbus](https://umbrel.local:6970/) from Umbrel and substitute your local hostname if it differs.
2. Select **Get Started** and create the first administrator account with your name, email and a unique password. There is no preset Nimbus password.
3. Add a private board and enter a service name and URL. Use an address your browser can reach. For status checks the Nimbus container also needs to reach the address. Inside that container, localhost means Nimbus itself.
4. Review sharing settings before inviting anyone. Nimbus permissions do not replace Umbrel login. Use credentials with limited permissions for optional integrations.

## Boundaries and backups

Neither the host Docker socket nor any host filesystem outside the app directory is mounted. Add services manually. Container discovery and Docker management are intentionally unavailable. PostgreSQL has no published port and runs on a private network.

Stop the app before copying both `data/postgres` and `data/uploads`, including the hidden `.secrets` directory. These contain boards, users, uploads and application encryption keys. Protect the backup and retain the Umbrel recovery material used to derive the database password. Restore the folders together with original ownership on the same PostgreSQL major version. Back up before updates or removal.

See the [Nimbus release](https://github.com/Turbootzz/Nimbus/releases/tag/v2.2.0) and [configuration guide](https://github.com/Turbootzz/Nimbus/blob/v2.2.0/docs/CONFIGURATION.md).
