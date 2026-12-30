# Telegram Desktop on Umbrel

A desktop client for Telegram chats and channels

## Getting started

An existing Telegram account is required. Link the desktop yourself and set a local passcode and automatic lock. Anyone with access to this shared desktop could read chats or send messages. Protect backups and revoke the session in Telegram Devices before uninstalling. External browser links are disabled. Save attachments in /exchange only when needed. Use a current browser with trusted Umbrel HTTPS. Allow time for software rendering. Keep Umbrel login enabled, use only trusted files, and never publish this shared session. Anyone with access can use the same profile.

## Files and backups

`Downloads/Telegram` in Umbrel Files is mounted read/write at `/exchange`. Other downloads are not shared. The home directory is `/config`. Stop the app before backing up `data/config` and the exchange folder separately. No host devices or Docker socket are exposed.
