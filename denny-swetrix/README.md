# Swetrix on Umbrel

A privacy-focused web analytics platform with custom events and funnels

Open Swetrix through Umbrel and register the first local account. Further registrations are disabled. Keep your password safe. Email recovery, invitations, external identity providers and S3 replay storage are not configured.

Create a project and use the Swetrix tracker on a site that can reach your Umbrel. Only the standard pageview, custom event, heartbeat and outbound collection paths are exempt from Umbrel authentication. Use a trusted HTTPS proxy limited to those paths for external websites. The suggested script loads from Swetrix unless you host it yourself. Keep the dashboard private.

Stop the app before backing up all data directories. Restore them together with the original Umbrel secrets. ClickHouse needs adequate memory and a supported CPU.
