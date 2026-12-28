# SpendSpentSpent on Umbrel

An expense tracker for daily purchases and recurring bills

Open SpendSpentSpent through Umbrel and sign up with your name, email and a unique password. The first user is the administrator. Turn off signups in settings once the intended accounts exist. Use the web interface. Native clients cannot perform Umbrel login automatically.

This package uses UTC and does not configure SMTP. Without SMTP, password recovery links appear in the service logs. Treat those logs as private. Flutter may load rendering resources from Google.

Stop the app before backing up the whole data directory. Keep the Umbrel secrets with the corresponding backup. The derived salt must remain unchanged to read encrypted data. Restore PostgreSQL 17 data and files together with their original ownership.
