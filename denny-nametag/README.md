# Nametag on Umbrel

A personal contact book with relationship maps and a journal

Use the local Umbrel HTTPS address and register one account. Keep your password safe: no SMTP server is configured for recovery or email reminders. Start with a group, add a contact and record a conversation in the journal. Calendar and CardDAV clients that cannot complete Umbrel login cannot reach the protected endpoints.

PostgreSQL stores the contact book. Uploaded photos live in data/photos. Stop the app before copying data/postgres and data/photos together. Restore both on the same PostgreSQL major version with original ownership and the same Umbrel app secrets. Protect this backup as personal data.

The scheduler runs the upstream reminder, trash cleanup and CardDAV jobs on UTC time. The app uses its built-in in-memory rate limiter rather than Redis. Geocoding is disabled. Optional external integrations contact their respective providers only when configured.
