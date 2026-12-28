# AirPipe on Umbrel

An encrypted file transfer relay for your own devices

Open AirPipe through your Umbrel HTTPS hostname. Sign in to Umbrel on both devices. Use /send for a mailbox transfer and open the full private link in the second browser. Treat the link and passphrase as secrets. Do not send Umbrel credentials to recipients.

This package is for browser transfers between your own devices. External command line clients cannot pass Umbrel login. Use mailbox mode to avoid the public STUN servers used for live peer discovery. Do not run installer commands from the landing page on Umbrel.

The default mailbox limit is 64 MiB per encrypted upload with 128 MiB total. To reduce it, set data/settings/upload-mib to a whole number from 1 to 64 and restart. Back up this settings directory only. Mailboxes expire after ten minutes and are deliberately held in temporary storage. Restarts discard pending transfers.
