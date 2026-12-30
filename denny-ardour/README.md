# Ardour on Umbrel

A multitrack audio workstation for editing and mixing

## Getting started

Start a session in /exchange and choose PulseAudio for playback or Dummy for offline editing if available. Back up the entire session folder including its media. This browser desktop is not intended for low latency recording or direct access to hardware interfaces. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Ardour` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
