# Dynacat on Umbrel

A customizable dashboard for bookmarks, calendars and widgets

Open Dynacat through Umbrel. Choose Empty page for a local start without example feeds. Click the pencil icon to add widgets or pages. The editor saves YAML files in data/config. Anyone able to open the app can change this configuration. Keep Umbrel authentication enabled and trust only the data sources you add. External widgets may contact third-party services. The host Docker socket is deliberately not mounted.

Stop the app before backing up data/config and data/assets together. Keep backups private because widget settings can include credentials. Restore both directories with write access for UID 1000.
