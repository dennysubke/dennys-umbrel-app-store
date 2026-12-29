# Review Board on Umbrel

A code and document review workspace for development teams

Sign in as admin with the password shown by Umbrel. Update the administrator email and password before adding accounts. Use the same Umbrel HTTPS address and port you used at installation. If your hostname changes, update the site domain and allowed hosts as described in the Review Board Docker guide.

This package is designed for browser access through Umbrel login. Use it with trusted users only. External RBTools clients cannot authenticate through the Umbrel login screen. Add only repositories you control. No external repository, outgoing mail server, Power Pack or document conversion service is configured.

Back up both the site directory and PostgreSQL data with the app stopped. Protect backups because the site configuration contains secrets.
