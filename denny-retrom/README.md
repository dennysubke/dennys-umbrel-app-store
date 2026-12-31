# Retrom on Umbrel

A searchable shelf for your retro game collection

## Add games

Open Retrom through Umbrel. On first install allow time and disk space for the verified EmulatorJS 4.2.3 archive (304 MB from GitHub) and extraction. Add your own files in Files under `Downloads/Retrom/Platform/Game Title/game.rom`. Use one folder per game. Choose **Library → Update Library** and search for the title. No games, BIOS or accounts are included. Browser play depends on the platform, firmware and browser isolation support. Desktop clients cannot bypass the Umbrel login.

## Security and backup

This is a single trusted library. Anyone with access can edit the server settings. Do not enter Steam or IGDB keys: Retrom can return the full configuration to its clients. Keep the database URL, library path and disabled telemetry unchanged. Online metadata and version checks may contact external services. Stop the app before copying its entire data directory and Downloads/Retrom separately. Restore both to their original locations with ownership intact and the same PostgreSQL major version before restarting.
