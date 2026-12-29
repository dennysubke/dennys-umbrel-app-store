# VSCodium Web on Umbrel

A browser workspace for editing and running code

Open the app through Umbrel HTTPS. The default folder is `/config/workspace`. Use File → New Text File, then save inside that folder. Browser shortcuts may differ from the desktop version. Extensions must support this environment.

No sudo password or extra connection token is configured. Keep Umbrel authentication enabled. Anyone with access can execute commands in this container. Do not expose the internal port. Stop the app before backing up `data/config`, which may contain private files.
