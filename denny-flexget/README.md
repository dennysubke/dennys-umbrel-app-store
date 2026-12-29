# FlexGet on Umbrel

An automation tool for filtering feeds and managing downloads

After Umbrel login use `flexget` and the generated app password. LinuxServer reapplies this password at startup. Edit `/config/.flexget/config.yml` using the web editor. Leave the web server enabled on 5050. Validate changes before enabling schedules. Only use trusted configurations: tasks can execute commands inside the container.

Back up `data/config` and `data/downloads` (mounted at `/data`) with the app stopped. Protect backups as they may contain feed credentials.
