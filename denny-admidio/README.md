# Admidio on Umbrel

A membership directory and event planner for clubs and associations

## Set up the club

Open the app through Umbrel over HTTPS using the device name. Finish the organization and administrator wizard immediately. The database is configured internally. If you see a database credential prompt, stop and check the installation. Use a unique administrator password. Sign in with that new account and review registrations and role permissions before adding any members.

## Access

Only trusted users who already have Umbrel access can reach Admidio. Do not share your Umbrel password. Public forms, feeds and external calendar subscriptions cannot bypass that login. Download an iCal file instead. No SMTP relay is configured. Do not rely on email delivery or password reset. The server may attempt to send mail or check for updates. Avoid uploading untrusted plugins or themes.

## Recovery

Stop the app before copying the complete data directory. It contains MariaDB, member files, the database configuration, plugins and themes. Back it up encrypted with the original Umbrel recovery material. Restore all directories together on the same version while stopped. Never initialize a new organization over a partial restore.
