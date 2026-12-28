# LetterFeed on Umbrel

A newsletter organizer that turns email into Atom feeds

Open Settings through Umbrel. Use a dedicated newsletter mailbox and an app-specific password where supported. The server must support IMAP over TLS on port 993. Review the search folder and leave moving messages and marking mail as read disabled unless you want to change the mailbox.

Add a newsletter, choose a slug and register its sender addresses. Use Process Now or let the scheduler check the mailbox. Open /api/feeds/all or /api/feeds/your-slug in your authenticated browser to retrieve Atom XML. Feed links are relative to the app. A standalone reader without an Umbrel session cannot fetch them. Do not publish the backend or share session cookies.

Everyone with access to this app shares one collection. Keep backups private: data/mail contains the SQLite database, imported mail and mailbox credentials. Stop the app before copying or restoring the entire directory and preserve file ownership.
