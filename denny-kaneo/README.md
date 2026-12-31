# Kaneo on Umbrel

A project board for tasks, timelines and deadlines

## Private workspace

Open Kaneo using the HTTPS device name provided by Umbrel. Avoid alternate hostnames and IP addresses: Kaneo validates the browser origin. Sign up as the first administrator using an email address and a unique password. Subsequent public registration and guest sessions are disabled. Create a workspace, open All projects and create your first board. Choose Add task in a column.

## Limits

This package runs the combined web and API image on internal networks with a private PostgreSQL database. No mail delivery, email recovery, S3 attachment storage, remote integrations or anonymous access are configured. Keep your credentials in a password manager. Use a separate browser profile if another app on the same hostname uses the default Better Auth cookies. Ports alone do not isolate cookies.

## Backup

Stop the app before copying its entire private data directory. Keep an encrypted backup of the matching Umbrel app seed as well. Restore the database with the same PostgreSQL major version and original ownership before starting Kaneo.
