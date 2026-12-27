# Ombi on Umbrel

A request portal for movies and shows on Plex, Emby and Jellyfin

Open Ombi through Umbrel and complete the setup wizard immediately. Keep SQLite for a small household, skip the optional media server step if necessary and create a local administrator with a unique password. Save it securely. Email recovery requires a configured mail server.

Connect Plex, Emby or Jellyfin with a server address reachable from the container, not localhost. Use separate Ombi accounts and review request limits before enabling automation. Media discovery uses external metadata services. Only request media you have permission to access.

Keep Umbrel login enabled on a trusted network. Native clients and callbacks without an Umbrel session cannot reach Ombi. Never share Umbrel owner credentials to grant access. Stop the app before backing up data/config. Restore the entire directory with its original ownership. It includes databases and private integration settings.
