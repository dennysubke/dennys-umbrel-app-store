# DBackup on Umbrel

A backup scheduler for databases and directories

Open the HTTPS tile and choose **Start fresh**. Register the administrator immediately with a unique password. Keep the Umbrel login enabled.

Add your own reachable database or directory source and a separate storage destination under **Connections**. Create a key in **Vault**, export it securely offline, and test a small job and restore before relying on a schedule. No host folders, Docker socket or other apps are mounted. Use dedicated accounts with the minimum permissions required.

The database and application files live under `/data`. Stop the app before copying that directory. The credential encryption key and authentication secret are derived separately from the Umbrel seed. Preserve the seed securely for recovery. A local destination inside `/data` shares the same disk and is removed on uninstall. Keep independent backups.

[Corresponding source](https://github.com/Skyfay/DBackup/tree/v5.1.0) · GPL-3.0.
