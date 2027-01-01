# OxiCloud on Umbrel

A personal cloud for files, calendars and contacts

## First visit

Open OxiCloud from the Umbrel dashboard on its local HTTPS hostname. Complete initial setup immediately with an email address and a unique password. Wait for the sign-in form, then use `admin` and your chosen password. Keep registration closed and the Umbrel login enabled.

## Storage and access

Use the browser to upload and organize your files. This installation does not mount the Umbrel home directory. External DAV clients cannot complete dashboard authentication. Public sharing, external storage and SMTP recovery are not configured. Do not rely on the trash as a backup.

Stop the app before backing up its entire app directory, including `data/library`, `data/postgres` and the app secrets. Restore these together on a compatible version. Uninstalling removes local data.

## Source

[OxiCloud](https://github.com/AtalayaLabs/OxiCloud) is distributed under the MIT license. This independent package uses its upstream image and a private PostgreSQL database.
