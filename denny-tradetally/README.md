# TradeTally on Umbrel

A trading journal for reviewing trades and tracking performance

Open TradeTally through Umbrel and register the first account. It becomes the administrator without an email verification step. Additional registrations require approval. This package is intended for private browser access. Never share Umbrel owner credentials.

Start with a manual entry or a supported CSV file. No brokerage credentials, paid data feeds, SMTP or billing services are configured. Remote clients and callback integrations may not work through Umbrel authentication. Treat financial records and logs as sensitive.

Stop the app before backing up the complete data directory. Keep the Umbrel secrets with the corresponding backup. Restore the PostgreSQL 16 directory, uploads and application files together with their original ownership. A journal export alone is not a full backup.
