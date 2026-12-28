# Sprout Track on Umbrel

A shared baby log for feeds, naps and diaper changes

For non-commercial use only. Follow the [upstream first-run instructions](https://github.com/Oak-and-Sprout/sprout-track/blob/1.6.8/README.md#L148-L151) for the factory PIN and family manager login. Open Sprout Track through Umbrel, enter the PIN and follow the setup wizard. Set a new family PIN and change the administrator password under /family-manager before entering any personal information. Do not share your Umbrel credentials or expose this service publicly.

Keep the family URL private. Use Log Entry for daily activities and Full Log for filtering and export. Push notifications are disabled. The upstream startup script prepares Prisma and migrates SQLite on startup. It may contact package registries. The service runs as the image default user to write timezone files and regenerate Prisma clients, with only DAC_OVERRIDE to write the mounted directories and no host ports.

Stop the app before upgrades and back up data/db, data/env and data/uploads together. Protect the backup as sensitive family data. It includes local databases, encryption settings and uploaded files. Restore all three directories with their original ownership while stopped, using the matching app version.
