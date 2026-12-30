# Visual Studio Code on Umbrel

A desktop source code editor with integrated Git

## Getting started

Only open trusted projects and extensions. The integrated terminal runs inside the app container and shares its files. Do not store credentials or rely on keyring integration. Use the editor for local work, not browsing. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/VSCode` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
