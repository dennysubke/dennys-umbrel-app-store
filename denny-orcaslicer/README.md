# OrcaSlicer on Umbrel

A desktop slicer for preparing filament prints

## Getting started

Choose your printer and filament in the setup assistant. Import a trusted model and check the profile before exporting. This package does not connect USB printers. Large models can be slow without a GPU. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/OrcaSlicer` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
