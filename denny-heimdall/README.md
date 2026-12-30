# Heimdall on Umbrel

A dashboard for launching apps and organizing links with tags

## First launch

Open Heimdall through Umbrel over HTTPS. The initial dashboard opens without a separate Heimdall password. Set a password under Users before sharing access. Leave Umbrel authentication enabled. This package does not use REMOTE_USER.

## Build your start page

Open Application list, add a shortcut, enter its name and a URL reachable from your browser, pin it and save. Use tags to group services. Press Ctrl+K to find a shortcut. Only connect trusted services and use limited, read-only API keys for enhanced tiles. Service integrations require connectivity from the container. A search provider receives any web searches you submit.

## Storage and recovery

The LinuxServer.io image runs its application as UID/GID 1000. The private config directory holds SQLite, the application key, settings, uploads and potentially sensitive integration details. Stop the app before backing up the entire data/config directory. Protect the backup and restore the complete directory with ownership intact before starting the same version. This is a separate installation on port 6848, not an upgrade or data migration from the official package.
