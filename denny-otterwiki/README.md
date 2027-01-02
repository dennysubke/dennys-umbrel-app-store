# An Otter Wiki on Umbrel

A Markdown wiki with Git history for every page

## First login

1. Leave **Require Umbrel login** on, trust the local certificate and open [An Otter Wiki](https://umbrel.local:6973/) from Umbrel. Use your own local hostname if it differs.
2. Choose **Register**. Enter your name, email and a unique password. The first registered user is the administrator. Sign in with that account. There is no default wiki password.
3. In **Settings**, review registration and access permissions. Restrict editing to people you trust. Anyone you invite also needs access through Umbrel. Do not share your Umbrel password.

## Write a page

Open a new page, give it a short title and try `## Checklist` followed by a list. Save it with a change note. Follow the history of the page to compare edits. Avoid putting secrets in the wiki because earlier revisions may keep them even after you remove the text.

## Backups

Stop the app before copying `data/wiki` from its app data folder. This directory maps to `/app-data` and includes the Git history, attachments, database and settings. Include hidden files. Restore with original ownership while stopped and back up before removal or updates. A Git checkout alone does not include all account settings.

See the [installation guide](https://otterwiki.com/Installation) and [upstream release](https://github.com/redimp/otterwiki/releases/tag/v2.29.0).
