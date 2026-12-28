# ghstats on Umbrel

A GitHub dashboard for long-term repository traffic

Open ghstats through Umbrel. Before the first sync, place your own token in data/config/github-token inside the app directory as a single line without a variable name. Use a secure local editor, owner 1000 and mode 0600. Restart the app. Never send the token to anyone. Replace it in place to rotate it and revoke the old token on GitHub.

Prefer a fine-grained GitHub token restricted to selected public repositories with read-only Administration (traffic) and Metadata access. Traffic requires repository push access. Sync runs on startup and hourly. No private repositories are requested. Check /health for sync status. Missing permissions or expired tokens can leave the dashboard empty. Cards and API endpoints require Umbrel authentication.

Stop the app before backing up data/storage, including SQLite sidecar files. Restore with the same ownership while stopped and provision a fresh token separately. Protect any full-device backups: they may contain the token.
