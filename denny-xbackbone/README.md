# XBackBone on Umbrel

A private library for screenshots and file uploads

Open the installer at `/install/` after signing in to Umbrel. Use the exact HTTPS origin shown in the address bar, including port 6818 but without `/install/`. Leave the default SQLite database and local storage paths in place. Enter your administrator email and a unique password. After installation, sign in as `admin` and open Upload.

This is a browser-only deployment. Even published files stay behind Umbrel login. Use the same hostname on subsequent visits. Stop the app before backing up `data/config`, including `www/xbackbone`. Update through the store rather than the built-in updater.
