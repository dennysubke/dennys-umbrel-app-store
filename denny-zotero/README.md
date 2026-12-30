# Zotero on Umbrel

A research library for references, notes and citations

## Getting started

Open Zotero and choose New Item to enter your first reference. You can work locally without a sync account. This is a separate desktop, not a connector for your own browser. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Zotero` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
