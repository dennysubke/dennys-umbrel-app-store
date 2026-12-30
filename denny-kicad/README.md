# KiCad on Umbrel

An electronics design suite for printed circuit boards

## Getting started

Choose the default settings and library tables when prompted. Keep each project in its own folder. Allow extra storage for the bundled libraries and time for first launch. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/KiCad` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
