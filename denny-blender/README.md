# Blender on Umbrel

A 3D creation suite for modeling and animation

## Getting started

Save scenes under /exchange and pack linked textures. CPU graphics are best suited to small scenes. The version follows the LinuxServer image tag. ARM64 uses the Ubuntu package and may run an older Blender than AMD64. Check file compatibility before moving projects. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Blender` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
