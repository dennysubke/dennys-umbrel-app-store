# Overlook on Umbrel

A homelab dashboard for service health and shortcuts

Press Ctrl+K or Command+K to search for the project links. The starter dashboard does not monitor any services.

For your own dashboard, put overlook.yaml and any optional .env and icons in a dedicated private folder. Grant read-only access in the Umbrel app settings, then restart. See the upstream configuration examples. Use reachable service addresses, not localhost, and only grant read access to each source. Never share the configuration folder. Anyone with dashboard access can see monitoring results.

The selected configuration takes precedence over the app data copy in data/config. Removing the folder grant restores the local dashboard. Back up your selected folder separately. No host socket or setup code is needed.
