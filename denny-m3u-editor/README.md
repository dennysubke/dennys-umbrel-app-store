# m3u editor on Umbrel

An IPTV playlist editor with a program guide

Use admin and the app password shown by Umbrel. The initial account migration uses this password instead of the upstream default. Set a recovery email before relying on password resets. The all-in-one image includes PostgreSQL 17, Redis and the streaming proxy. No devices or extra ports are exposed.

Import an authorized playlist and its XMLTV guide. Use the web interface for editing. External players and API clients without an Umbrel session cannot use protected URLs. Network discovery and hardware acceleration are not provided. Never share playlist URLs containing credentials.

Stop the app before copying data/config, data/postgres and data/public together. Keep the backup private and retain the original Umbrel secrets. Noncommercial use only. See NOTICE for attribution and license terms.
