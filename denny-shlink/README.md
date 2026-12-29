# Shlink on Umbrel

A URL shortener with custom links, tags and visit statistics

Open Shlink on the stable HTTPS device domain, then select My links. The official client receives its server configuration and administrator API key automatically through the authenticated proxy. Treat browser storage and exported settings as confidential. Do not disable Umbrel authentication. Links under /s/ require that same login. Use a stable device domain and port. No geolocation database or external title lookup is configured.

Stop the app before backing up data/database. Restore using the same Umbrel app seed and domain. Keep your Umbrel backup private.

The read-only ShortUrlStringifier.php override is derived from Shlink 5.2.1 under MIT. Upstream discards nonstandard ports when building the short URL. This override retains the port alongside the host. Review it against each upstream release and remove it once upstream preserves ports.
