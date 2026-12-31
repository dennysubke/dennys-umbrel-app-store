# farmOS on Umbrel

A farm journal for equipment, maintenance and observations

## Private farm records

Allow time for Drupal to finish its one-time setup. Open the HTTPS address in Umbrel and sign in as manager with the generated app password. Change it in your profile and save it securely. The initial address is a non-deliverable placeholder. Do not expect password recovery by mail. Choose Records → Assets and add equipment. The Equipment, Maintenance and Observation modules are installed. Rename Orchard Farm and configure other modules in Setup. Drupal automated cron runs during visits and may slow an occasional request.

## Scope

The server is isolated and uses a local SQLite database. No outgoing email, remote OAuth clients or satellite services are configured. Browser maps can request external tiles and send the viewed area and your IP address to their provider. Use the app behind Umbrel only. A networkless helper assigns the two fresh mount roots to www-data without changing existing contents. The service runs as www-data with all capabilities dropped.

## Back up and restore

Stop farmOS. Copy the entire data folder including sites (settings and public files) and private (database and private uploads) together. Keep an encrypted backup of the matching Umbrel seed. Restore both folders with original permissions on the same release before starting. Never remove individual files to restart installation. Partial installations stop rather than overwrite existing records. Consult the [upstream upgrade procedure](https://github.com/farmOS/farmOS/blob/4.1.1/docs/hosting/update.md) before migrations.
