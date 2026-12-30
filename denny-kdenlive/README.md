# Kdenlive on Umbrel

A multitrack video editor for non-linear editing

## Getting started

Copy footage into /exchange before importing. Keep source clips alongside the saved project and use lower resolution proxies for large files. Rendering uses the CPU and needs free disk space. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Kdenlive` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
