# TubeSync on Umbrel

A YouTube channel and playlist sync tool for your media server

Umbrel protects the interface. Open the app via your Umbrel device domain over HTTPS. No second login is needed. Under Sources, add a playlist you control. Check format choices, filters and deletion settings before you enable regular sync.

The private data/downloads folder maps to /downloads. This prevents the container's recursive ownership changes from affecting shared Files folders. Media server notifications do not grant file access. This package does not mount other apps' libraries.

Stop TubeSync before backing up data/config and data/downloads together. Protect both backups and Umbrel secrets. Removing the app can remove all downloaded files.
