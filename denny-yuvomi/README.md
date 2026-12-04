# Yuvomi on Umbrel

A shared family planner for calendars, chores, meals and budgets

Install **Yuvomi** from Denny’s Community App Store. Trust the local certificate in Umbrel’s HTTPS settings and open Yuvomi from the dashboard. For a device named `umbrel`, the address is `https://umbrel.local:8826`.

Create the first administrator account before sharing the address. Sign in, set your household’s time zone, then invite family members. You can copy an invitation link directly. To send invitations or password resets by email, configure SMTP in Yuvomi’s household settings.

## Phones and custom domains

Open the same HTTPS address on your phone to add Yuvomi to the home screen. If you use your own HTTPS domain, set **BASE_URL** in the Umbrel app settings before registering passkeys. If you also use the official Umbrel edition, give each installation its own hostname or browser profile so their sign-in cookies stay separate.

## Back up and restore

Yuvomi generates its database encryption key and session secret on first start. To make a manual backup, stop the app and copy the complete `data/` directory, including `app/.secrets/`. Restore it before starting the app. Keep a separate copy of the database key with any Yuvomi database backups you export.

The `app/` directory contains the encrypted database and keys. `backups/` holds local Yuvomi backups and `modules/` holds custom modules. Documents use the database by default. To use the separate `documents/` directory, enable **DOCUMENT_STORAGE_LOCAL_ENABLED** in Umbrel and select local storage in Yuvomi. Include that directory when backing up locally stored documents.

[Project and user guides](https://github.com/ulsklyc/yuvomi) · [Release notes](https://github.com/ulsklyc/yuvomi/releases/tag/v2.98.0)
