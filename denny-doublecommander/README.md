# Double Commander on Umbrel

A two-panel file manager for sorting project files

## Getting started

Place copies of your files in the exchange folder first. Open it by entering cd /exchange on the command line in Double Commander. Deleting a shared file affects the copy in Umbrel Files. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/DoubleCommander` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
