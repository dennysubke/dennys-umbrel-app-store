# Investbrain on Umbrel

An investment tracker for portfolios, transactions and dividend history

Open the app through Umbrel at its local HTTPS address and register your first account. That account is the administrator. Use a unique password. Registration stays open to people who can sign in to Umbrel. SMTP is not configured, so password reset emails and invitations will not arrive.

Create a portfolio and add trades or import a spreadsheet. Yahoo Finance is the default market data provider. Market requests can reveal symbols of interest. No AI service or paid API is configured. Optional providers may charge fees and receive portfolio information if you configure them. This package is for noncommercial use under CC BY-NC 4.0.

Stop the app before copying data/postgres, data/storage and data/valkey together. Protect the backup and retain the original Umbrel seed. Restore all directories with their original ownership and the same app ID and database major version. Storage includes private signing keys. Valkey holds sessions and queued jobs.
