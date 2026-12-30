# FreeCAD on Umbrel

A parametric CAD workspace for mechanical designs

## Getting started

Complete the first launch screen, then create a document and choose a workbench. Save editable projects in FCStd format. Software rendering works best with smaller parts. Never run untrusted macros. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/FreeCAD` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
