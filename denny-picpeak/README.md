# PicPeak on Umbrel

A private photo gallery manager for events and client proofing

## First use

Use the device name over trusted HTTPS. The app opens at `/admin`. In the web container terminal, run `cat /data/db/SETUP_TOKEN` privately. Enter the one-time value in the wizard and create an administrator with a unique password. Never paste the value into chat, tickets or logs. Select the features you need and decline optional reporting unless you want it.

## Operation

Create a gallery with a name, event date and separate password. Check the expiration and download policy before uploading. Keep originals separately. This single-container edition is meant for modest libraries. Leave room for previews, transcodes, archives and backups. Shared links still require Umbrel authentication. Do not distribute your Umbrel login. No public endpoint, updater, payment service, SMTP server or separate AI worker is included. Update checks may contact upstream. Optional reporting, mail and payment integrations can send data off device if enabled; review terms and costs first.

## Backup and recovery

Stop PicPeak, back up the entire `data/state` folder securely including the SQLite database, signing key and photos. Restore the complete set with its original ownership and modes while stopped on the same version. Start the app and check sign-in and a known gallery before upgrading.
