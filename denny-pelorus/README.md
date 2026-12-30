# Pelorus on Umbrel

A workspace for guiding a Linux desktop with an AI assistant

## First use

Open over Umbrel HTTPS on a trusted network. The left pane sets up your model and the right pane displays the shared desktop. You can also use `/selkies/` for the desktop alone. No model or subscription is included. For chat, choose a compatible endpoint reachable from the container and supply your own credentials privately. Prefer a trusted local server. Hosted models may charge per request.

## Access and privacy

Anyone granted access can control this desktop and use saved connections. Pelorus can read desktop contents, take screenshots, change files and act on instructions found in untrusted content. Do not enter sensitive information or use a privileged account. Keep sharing disabled and always review actions. Never expose the internal HTTP port or grant host access. No Umbrel files are mounted. The stock Chrome launcher disables browser isolation, so this package blocks that launcher; the Chrome shortcut and external browser links will not open through it. Use the other installed applications instead. Webcam, gamepad, remote command and direct graphics access are disabled in the streaming configuration.

## Backup

Stop the app before copying `data/config` and restore with the same permissions. Protect the backup as private data. Version follows the LinuxServer.io package tag because Pelorus is part of Selkies.
