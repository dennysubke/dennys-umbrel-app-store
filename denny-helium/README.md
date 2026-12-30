# Helium on Umbrel

A Chromium-based web browser with a shared profile

## Getting started

Use only trusted sites. Every viewer shares the profile, history and local network access. Never save credentials. Choose /exchange explicitly when saving a file. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Helium` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
