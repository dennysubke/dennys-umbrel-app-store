# SFTPGo on Umbrel

A secure file transfer server with per-user folders

Open WebAdmin and sign in as manager with the initial password shown by Umbrel. Change it immediately. Create a separate user with a strong password or SSH public key and only the permissions needed. Use the same host as Umbrel with port 6919 in an SFTP client. Compare the server fingerprint with Server Manager → Status before accepting it. The direct SSH listener uses SFTPGo authentication, not the Umbrel web proxy. Restrict it to a trusted LAN. Do not enable router port forwarding.

Open /web/client on the same web origin for browser transfers. External public shares are not supported through the authenticated proxy. Stop the app before backing up data/state (database and host keys) and data/storage (files and backups) together.

SFTPGo by Nicola Murino and contributors. This independent package is not endorsed by the project. [Corresponding source for SFTPGo 2.8.0](https://github.com/drakkan/sftpgo/tree/v2.8.0).
