# Local Content Share on Umbrel

A shared clipboard for text and files on your local network

## First use

Install Local Content Share and leave **Require Umbrel login** enabled. Open it from Umbrel or visit [your clipboard](https://umbrel.local:6967/) using your own Umbrel hostname. Trust your Umbrel certificate and sign in to Umbrel on each device. The app has no separate password or setup wizard.

## Transfer text or a file

1. Select **New**, give the note a name and paste some text. Choose **Never** to keep it or select a timed expiry. Submit the form.
2. Open the app on your other device and select the note to read it. For files, make a separate entry and use the download control. When you attach a file, the app ignores the text in the same submission.
3. Delete transfers you no longer need. Expiration removes content automatically. Do not rely on this clipboard as your only copy.

## Privacy and backups

This is one shared space. Anyone with access can read, change or remove items. Only share it with trusted users. Keep it private and do not forward its port or store secrets here.

Stop the app before backing up the whole `data/clipboard` directory in the app data folder. It maps to `/app/data` and holds files, text, notepads and expiration metadata. Restore the directory while stopped, preserve ownership and start the app again. Back up before uninstalling.

## Package

The [v37 source](https://github.com/Tanq16/local-content-share/tree/v37) and [upstream image](https://hub.docker.com/r/tanq16/local-content-share) are maintained by Tanq16. Upstream publishes the container as `main`, not `v37`. This package fixes the multi-platform digest rather than following changes to that tag. The service runs as UID and GID 1000 behind the Umbrel proxy without a separate host port.
