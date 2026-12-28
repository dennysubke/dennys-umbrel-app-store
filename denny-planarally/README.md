# PlanarAlly on Umbrel

A virtual tabletop for maps, dice and roleplaying games

Choose Register to make a local account, then create a game from the dashboard. Registration is open behind Umbrel login. Your players need authorized access through Umbrel. Do not share your Umbrel password to invite players.

The game server listens on port 8000 inside the app network. Only the authenticated proxy is exposed. Outbound mail is not configured. Install only trusted mods because they run in the browser.

Stop PlanarAlly and back up data/server, data/assets and data/mods together. The server folder includes config.toml and the SQLite database. Restore the folders with their original ownership while stopped. Temporary exports are not backups.
