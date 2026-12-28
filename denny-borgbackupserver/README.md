# Borg Backup Server on Umbrel

A control panel for scheduling and monitoring Borg backups

Open the dashboard through Umbrel on HTTPS port 6716. Sign in as admin with the password supplied by Umbrel. Change it and enable two-factor authentication. Use only a trusted LAN. Never forward the ports to the internet. This does not automatically back up Umbrel.

Add a client and open its Install tab. Use the per-client key with a separately installed agent, such as marcpope/borgbackupserver-agent:2.102.5. Configure BBS_SERVER with the Umbrel HTTPS origin including port 6716 and BBS_API_KEY with that client's key. The agent must resolve the Umbrel hostname and trust its certificate authority. Verify the SSH host key on first use. Protect agent credentials and grant the agent only the source directories you need.

The web installer and agent download endpoints remain behind Umbrel login. Do not run the generated one-line installer. Install and update agents separately. Only the eight token-authenticated agent routes are exempt from browser login. TCP port 6717 is for key-based Borg SSH traffic, not the dashboard.

Use the local repository storage under /var/bbs. Monitor available space and test a restore before relying on any backup. Stop the app before copying data/server in full, preserving numeric owners, permissions and links. Keep the copy encrypted and off the device: it includes databases, backups, SSH keys and encryption settings. Do not uninstall without a verified independent copy.
