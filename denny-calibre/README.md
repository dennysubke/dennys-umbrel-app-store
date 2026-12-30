# Calibre Desktop on Umbrel

A desktop library for organizing and converting ebooks

## First launch

Use a current desktop browser over trusted Umbrel HTTPS. Choose the default library under `/config` and the generic reader if unsure. This is the desktop application, not Calibre-Web. Use only trusted files, keep Umbrel login enabled and do not expose the session publicly. No extra content server or direct USB device is provided.

## Exchange and backup

Use `Downloads/CalibreDesktop` in Files for imports and exports. It is mounted read/write at `/exchange`. Import with Add books; use Save to disk for exports. Keep the active library separate from COPS. Stop the app before backing up `data/config` and the exchange folder separately. The desktop uses software rendering and may take a moment to appear.
