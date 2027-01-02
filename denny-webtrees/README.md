# webtrees on Umbrel

A family tree you can research and edit with relatives

## First sign-in

1. Leave **Require Umbrel login** enabled. Trust your Umbrel HTTPS certificate and open [webtrees](https://umbrel.local:6969/) with the local hostname assigned to your device. Use that hostname rather than an IP address for consistent links.
2. Choose a language and review the server checks. Select **SQLite**, enter `webtrees` as the database name without an extension and leave the table prefix unchanged. This package is configured for that database. No separate database server is needed.
3. Enter your name, administrator username, email address and a unique password. There is no default login. Store your credentials safely because email recovery needs a working mail configuration.
4. Create a tree with a descriptive title and a short identifier, or import a GEDCOM file. Check privacy rules for living people before adding users. Umbrel login is still required even for users who have a webtrees account.

## Storage and updates

The persistent `data/genealogy` folder maps to `/var/www/webtrees/data`. Keep media inside the default data directory. Before updating or uninstalling, stop the app and copy this entire folder, including the SQLite database, media and configuration. Restore it while stopped and preserve ownership. A GEDCOM export alone does not back up photographs or accounts.

Use the Community Store to update the container. Changes made to its application files will not survive replacement. This package uses the [NathanVaughn image](https://github.com/NathanVaughn/webtrees-docker) rather than an image published by the [webtrees project](https://github.com/fisharebest/webtrees/releases/tag/2.2.9).
