# Cinephage on Umbrel

A media library manager for movies, TV and music

Open the app through Umbrel using your device domain over HTTPS. Register the first administrator and enter your TMDB API key when prompted. Keep Umbrel authentication enabled. External clients cannot bypass the Umbrel login.

Use /media as the library root and /downloads for staging. These directories are private to Cinephage, not the shared Umbrel Files library. External downloaders need their own compatible file transfer arrangement. No GPU or Docker socket is exposed.

Stop Cinephage before backing up data/config, data/media and data/downloads. Protect the backup and Umbrel secrets because they contain account and service credentials.
