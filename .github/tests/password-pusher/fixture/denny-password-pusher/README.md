# Password Pusher on Umbrel

A private drop for secrets with an expiration date

## Claim the administrator account

Use the local HTTPS hostname opened by Umbrel. Open the first-run page, then privately run `cat /opt/PasswordPusher/storage/first_run_boot_code.txt` in the web container terminal. Enter the one-time value in the form and set a unique administrator password. Do not copy the code into chat or tickets. The app removes the file when setup succeeds. The upstream instructions refer to logs; this package suppresses process output because the server prints the setup code.

## Private use

Keep the Umbrel login enabled. Only use this for transfers between trusted browsers that can already sign into this Umbrel. Do not give anyone your Umbrel login. New pushes require a Password Pusher account. Public signups, external email recovery and update checks are off. Keep the administrator password safe. Check available disk space before sending large files.

## Data

SQLite, account data and attachments are under `data/storage`. Backups can retain expired information. Keep backups private and restore only with the original Umbrel secrets: changing the encryption key prevents access to existing data. Stop the app before copying data. Removing the app deletes app storage.

## Source

[Password Pusher](https://github.com/pglombardo/PasswordPusher), Apache-2.0. This independent package uses the upstream image with its built-in worker.
