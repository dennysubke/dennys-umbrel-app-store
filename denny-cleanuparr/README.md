# Cleanuparr on Umbrel

A download queue manager for Radarr and Sonarr

Set up your account behind the Umbrel login. If you enable two-factor authentication, keep your recovery information private. Connect a supported media manager and download client using API addresses reachable from the container. Browser-only sign-in can prevent connections.

Start with monitoring. Review strikes and exclusions before activating cleanup. A client can delete data on request even without a shared folder. Keep backups of important files. Direct filesystem features are not configured.

Stop Cleanuparr before backing up data/config. It contains sensitive account and integration details. Store the backup securely.
