# Review Board on Umbrel

A code review workspace for discussing changes and tracking feedback

Sign in as admin with the password shown by Umbrel. Update the administrator email and password before adding accounts. Use the same Umbrel HTTPS address and port you used at installation. If your hostname changes, update the site domain and allowed hosts as described in the Review Board Docker guide.

Community Edition is free and self-supported. No paid plan or trial is activated by this package. Advanced document comparisons require an optional paid plan.

This package is designed for browser access through Umbrel login. Use it with trusted users only. External RBTools clients cannot authenticate through the Umbrel login screen. Add only repositories you control. No external repository, outgoing mail server, Power Pack or document conversion service is configured.

Back up both the site directory and PostgreSQL data with the app stopped. Protect backups because the site configuration contains secrets.