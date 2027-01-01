# Flowplan on Umbrel

A team workspace for task boards and wikis

Open the HTTPS tile on your local Umbrel hostname. Create the first account immediately using an email address and a unique password. The first user is the administrator. No mail server is configured, so keep your credentials safe.

Open Product roadmap and switch from All tasks to Board. Open Team handbook to edit notes. The SQLite database and uploads are stored in `/app/data`. Stop Flowplan before backing up the complete data directory.

The Umbrel login protects all routes, including shared links. Keep it enabled and do not forward ports. This setup targets local browser access, not unauthenticated integrations. Optional external services are not bundled.

[Corresponding source](https://github.com/yannicschuller/flowplan/tree/v0.17.1) · AGPL-3.0.
