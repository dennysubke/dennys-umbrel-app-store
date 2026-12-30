# VLC on Umbrel

A media player for videos and custom playlists

## Getting started

Choose Media then Open File and browse to /exchange. Video is decoded on the server and streamed to your browser. High resolution playback can be limited by CPU and network speed. Optical drives are not exposed. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/VLC` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
