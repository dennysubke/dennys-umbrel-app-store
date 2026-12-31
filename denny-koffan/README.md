# Koffan on Umbrel

A shared grocery list sorted by aisle

## First visit

Open Koffan through Umbrel. Sign in as `admin` with the generated app password shown by Umbrel. Change it in the account settings. The initial password only seeds the first account on a fresh database. Use separate Koffan accounts for collaborators who already have authorized access through Umbrel. Do not share the Umbrel owner password.

## Shopping and storage

Create a list, add sections in the order you visit them and enter items with quantities. Use the same secure origin when reconnecting and wait for offline edits to sync before clearing browser storage. The browser may keep a local copy. Only use trusted devices. The app checks GitHub for version information. Native clients that cannot pass Umbrel authentication are not supported.

Stop Koffan and back up the entire `data/state` folder, including SQLite sidecar files. Restore with original ownership while stopped. Keep backups private and off the device.
