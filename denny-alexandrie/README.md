# Alexandrie on Umbrel

A private workspace for Markdown notes and team wikis

Open Alexandrie from the dashboard, trust your Umbrel's local HTTPS certificate on this device, and choose **Sign up** on the login screen. Your account can immediately create notes, workspaces and teams.

For instance administration, copy your numeric ID from **Settings → Profile** in Alexandrie. Enter it under **ADMIN_ACCOUNTS** in Umbrel's app settings and save. Multiple IDs can be separated by commas. Set **CONFIG_DISABLE_SIGNUP** to `true` to close registration. Password reset by email is available after configuring SMTP in the same settings.

## Files and backups

MySQL stores accounts and notes in `data/mysql`. RustFS stores attachments and temporary ZIP exports in `data/rustfs`. Use Alexandrie's backup screen to download a ZIP. Attachment links grant read access to anyone who can reach your Umbrel and knows the link. ZIP download links are signed and expire after 24 hours.

For a full instance backup, stop the app before copying its data directory, or use Umbrel's backup feature. If updating the retired 8.11.0 package, take that backup first. This release reuses the same directories and port and replaces the old service credentials. Sign in again with your existing Alexandrie account after the update.
