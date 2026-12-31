# Backrest on Umbrel

A control panel for scheduled restic backups and file recovery

## First backup

Open Backrest through Umbrel, choose a permanent instance ID in Settings and save. Keep Umbrel authentication enabled. Backrest also offers its own accounts. Only grant access to trusted administrators: hooks and commands run inside the application container.

Put files in `Downloads/Backrest` using Files. Add a repository with an independent, strong password. For a local trial use `/work/Vault`. For real protection use an independent remote destination and review the provider's costs and privacy terms first. External services receive connections and encrypted repository data when configured. Never put a repository inside the source folder.

Create a plan for `/exchange`, choose a schedule and retention policy, then select **Backup Now**. Check the snapshot under **List View** and test a restore to a fresh folder such as `/exchange/Recovered`. Inspect the result in Files before replacing anything.

## Recovery and limits

Only the dedicated Backrest folder is shared for reading and writing. Other apps, host paths and Docker are not exposed. This is not a full Umbrel backup. The local vault shares the device's failure domain and consumes disk space.

Save the repository address and password separately. Stop the app before copying `data/work` (configuration including credentials, database and any local vault) and the separate exchange folder to protected storage. Restore both with ownership intact while stopped or reconnect an existing repository by its address and password. Verify a sample restore before relying on any backup.

[Source and documentation](https://github.com/garethgeorge/backrest) · [Release](https://github.com/garethgeorge/backrest/releases/tag/v1.15.1)
