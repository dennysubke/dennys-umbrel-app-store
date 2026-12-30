# darktable on Umbrel

A photography workspace for non-destructive editing

## Getting started

Use Add to library to catalog working copies. Keep originals and XMP sidecars together when backing up. Large RAW files take longer to develop without graphics acceleration. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/darktable` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.

## Architecture versions

LinuxServer.io build ls235 includes darktable 5.6.2 on AMD64 and 5.6.1 on ARM64. Keep a backup before moving a library between versions.
