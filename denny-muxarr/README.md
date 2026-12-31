# Muxarr on Umbrel

A track editor for multilingual video libraries

## First scan

Choose a username and strong password on the Security page. Keep local network bypass disabled. Skip optional integrations unless you have a compatible service. The Umbrel login protects all routes, including incoming webhooks.

Copy a video to `Downloads/Muxarr` in Files. Create a profile for `/media` only. Keep automatic processing off, review language rules and use **Save Settings & Scan**. Open the file from Library and inspect the track preview. Keep your preferred audio and accessibility tracks. Test the result on a copy before queueing multiple files.

## Data and safety

The dedicated `Downloads/Muxarr` folder is writable. Never place your only copy there. Processing can replace files, alter metadata or discard tracks. Keep space for temporary output. Do not select `/config` or system folders for scanning.

The SQLite database, signing keys, profiles and history are private to `data/config`. Stop after active jobs finish, then back up that directory encrypted. Restore on the same version with ownership 1000:1000. Restore media separately from the original files.
