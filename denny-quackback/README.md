# Quackback on Umbrel

A support inbox and feedback board for product teams

Open the app through your Umbrel hostname. Create the first owner account with a password and name your workspace. Save the login securely: outbound email and password reset delivery are not configured. Do not share Umbrel credentials. Public embeds, external callbacks and incoming webhooks may not work behind Umbrel authentication. The optional browser importer, AI providers and third-party integrations are not enabled by this package.

The web service runs migrations on startup. PostgreSQL with pgvector stores workspace records. Silo stores uploads in a private bucket created by a one-shot client. Services communicate over isolated Docker networks. Changes to the Umbrel hostname require an app restart. Keep your Umbrel installation secrets: they protect stored application settings.

Before upgrading, stop the app and back up data/postgres and data/objects together with your Umbrel secrets. Restore both directories with original ownership on the same PostgreSQL major version before restarting.
