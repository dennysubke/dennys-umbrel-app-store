# Leafen Pages on Umbrel

A notebook where project plans become interactive boards

## Claim your workspace

Open `/setup` on your trusted local network using the same HTTPS address each time. Choose your language, enter the setup code from Umbrel’s app credentials if requested, and give the first administrator a name. The setup code is not your account password. Before closing the browser, open Settings → Account → Backup login and add an email address and a unique password. Keep this browser signed in until you have verified the second login. There is no outbound email recovery.

## Storage and isolation

Only Pages runs here. Allow 2 GB RAM plus system overhead. The server has no external network access; remote AI, SSO and external sync are out of scope. Web container logging is disabled to keep setup links private. Stop the app before copying `data/state` and `data/backups` together. Keep an encrypted copy off the device; local backups share the same disk. Restore with the app stopped and preserve ownership (65532:65532).

## Credits

Leafen is licensed under AGPL-3.0. Gallery imagery uses cropped frames of board, comments and hero and the Pages icon from [Leafen’s original README assets](https://github.com/leafen-org/leafen/tree/v1.0.1/assets/readme), with original captions and artwork added.
