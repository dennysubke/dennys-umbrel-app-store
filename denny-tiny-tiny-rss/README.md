# Tiny Tiny RSS on Umbrel

A feed reader with filters, labels and separate user accounts

After Umbrel authentication, use admin and the app password from Umbrel. Upstream resets this administrator password at every start. Use Preferences to create individual readers. Subscribe only to trusted sources: feed requests originate from your server. External clients cannot bypass the Umbrel login.

Stop all services before backing up data/postgres and data/site together. Restore both with original ownership using the same Umbrel app secrets and PostgreSQL major version. OPML is a portable alternative for subscriptions only.
