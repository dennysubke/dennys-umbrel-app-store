# Certimate on Umbrel

A visual workflow editor for TLS certificates

## First sign-in

Use the Umbrel terminal for the web container and privately run `printenv CERTIMATE_ADMIN_PASSWORD`. Sign in as `owner@example.org` using that installation-specific password, then immediately change both in Settings → Account. The variable is for initial setup only. Do not share the terminal output.

## Start with a draft

Choose Workflows → Create workflow → Monitoring template. Double-click the workflow name to rename it. Configure each node before publishing or activating. A draft does not contact a certificate authority. Live workflows need authorized endpoints, outbound connectivity and, where applicable, a domain and narrowly scoped provider credentials. No provider is configured for you. This package does not expose a challenge port or modify Umbrel certificates.

## Storage and trust

Only trusted administrators should use this service. The app can connect to network services and handle private keys. Protect the full `data/storage` directory and all backups as secrets. Stop the app before copying this directory and keep an encrypted backup before uninstalling. A networkless helper sets ownership of the storage directory on first installation. The web service runs without Linux capabilities.
