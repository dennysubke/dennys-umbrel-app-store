# DokuWiki on Umbrel

A wiki that keeps your knowledge in plain text files

After Umbrel login, replace the path with `/install.php` on the same host and port. Set the title and create an administrator with a unique password. Keep ACLs enabled, select Closed Wiki and turn off self-registration and optional statistics. Save, then restart DokuWiki from Umbrel to remove the installer. Reopen the app at `/` and sign in with the account you created.

Create the start page and link to a new page with `[[guides:backup]]`. Follow the link to write your first guide. Use Old revisions to compare edits. Back up `data/config` while stopped. Install only trusted extensions: they run server-side code.
