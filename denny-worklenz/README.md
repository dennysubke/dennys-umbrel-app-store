# Worklenz on Umbrel

A project workspace for planning tasks and tracking team progress

Open Worklenz over HTTPS using your Umbrel device domain. Register with an email address and a unique password. Set up a workspace and project, and skip invitations. Registration is available behind the Umbrel login. Use a private, trusted device. Save your password securely because email recovery is not configured.

PostgreSQL and local uploads live under data/database and data/storage. Stop the app before backing up both folders together and retain your Umbrel recovery information. The initial schema runs on an empty database only. The backend applies upstream migrations before startup. Do not downgrade a migrated database.

This installation does not include SMTP, cloud storage, Google login or a separate client portal. External integrations and links shared with people outside Umbrel are not supported.
