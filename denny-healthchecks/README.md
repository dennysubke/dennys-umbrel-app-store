# Healthchecks on Umbrel

A watchdog for scheduled jobs and backups

Open the app through Umbrel and use the provided email and password in the password form. Registration is disabled. Change the password in account settings. The initial address is a placeholder, not a working mailbox. Remove the default email integration and test a webhook before relying on notifications. Email recovery requires separate mail configuration.

Give each job a check and choose its period and grace time. Send an HTTPS request to its private ping URL after a successful run. Only `/ping/` routes are exempt from Umbrel login. Treat each ping URL as a secret and make sure the sending machine trusts the Umbrel certificate and can reach its hostname. The SMTP listener is not published.

Back up `data/config` with the app stopped. Keep the SQLite database and generated signing key together.
