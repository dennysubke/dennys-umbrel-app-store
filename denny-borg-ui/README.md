# Borg UI on Umbrel

A local archive manager for Borg backups

## First visit

Open the web container terminal in Umbrel and run `printenv INITIAL_ADMIN_PASSWORD` privately. Sign in as `admin` and immediately replace this initial password. Choose No thanks to decline analytics and error reports. The backend runs on an internal network; the browser can still contact external services. Use only a trusted browser.

## Local archives

Place ordinary readable files in Downloads/BorgUI/files. This folder is available read-only as `/local/files`. Use Repositories to create a local Borg repository at `/backups/notes`. Select encryption, save the passphrase and key independently, then create a backup plan with `/local/files` as source. Run it manually and check Activity. Test restoration into a new directory such as `/backups/recovery` outside the repository. Inspect the restored files from the web container terminal. Never select the repository as a source.

## Limits

Only the dedicated Downloads subfolder is shared. No host paths outside it, Docker control, remote storage, privileged mounts or SSH setup are provided. Avoid untrusted scripts. The preparation service adjusts ownership of the two app directories only. Private state and archives share the Umbrel disk and disappear on uninstall. Maintain separate off-device copies before relying on any backup or removing this app.
