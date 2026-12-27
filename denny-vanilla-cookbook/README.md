# Vanilla Cookbook on Umbrel

A recipe manager with shopping lists and cooking history

Open the HTTPS address supplied by Umbrel. Use the local hostname rather than an IP address or an alternate domain: the application uses its configured origin for cookies and requests. Complete setup to create the administrator and choose units and language. Review registration and privacy settings before inviting others. The Umbrel login remains required.

Save a recipe manually or import a public recipe URL. Imports can contact third-party sites. Optional external sign-in and AI services are not configured. No paid service is required for the local cookbook.

Stop the app before copying data/db and data/uploads together. Restore both from the same backup with ownership preserved and then start the app. The non-root service does not run the upstream root-only cron scheduler. Arrange regular backups of both folders; a SQLite copy alone omits your images.
