# Davis on Umbrel

A CalDAV and CardDAV server for calendars and contacts

Open the app and sign in to Umbrel. Select the administration interface, then use admin and the app password from Umbrel. Create a sync user under Users and Resources. Do not reuse your Umbrel password.

Use https://umbrel.local:6788/dav/ with the actual hostname of your Umbrel. Your device must trust the Umbrel certificate. The DAV endpoint uses Davis authentication rather than browser sessions. The discovery paths redirect clients to DAV. Public calendars and WebDAV file storage are disabled.

This setup uses SQLite for personal use, not a high-volume shared server. Diagnostics can flag the database choice and missing mail settings. Outgoing invitation email is not configured.

Stop Davis before backing up data/database. Retain the database and Umbrel recovery information together. Do not change the authentication realm when migrating an existing archive.
