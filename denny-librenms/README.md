# LibreNMS on Umbrel

A network monitor for devices, interfaces and alerts

Open the HTTPS app after trusting your Umbrel certificate. Complete the first administrator form immediately and use a unique password. Finish the wizard and sign in with that account. The application key is stored under data/nms. Keep the key and backups private.

Add only devices you administer. Use a dedicated read-only SNMPv3 account when possible. Polling generates traffic to configured targets; use a device hostname or its reachable address, not localhost. Historical graphs need several polling cycles. The dispatcher runs separately. The app does not expose a database, syslog or trap listener to the host. An external mail transport is not bundled. Leave optional reporting disabled if not needed.

Stop the app before copying data/nms and data/db together. Restore both on the same Umbrel with the same app secrets. Redis is ephemeral. Update through the community store rather than the built-in updater.
