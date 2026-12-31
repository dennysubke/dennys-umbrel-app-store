# nexdiary on Umbrel

A family journal with a private diary for each person

## First visit

Open nexdiary through Umbrel over HTTPS. Paste the app password shown by Umbrel into the setup code field. Choose a separate username and a new private password for the first operator. The code only applies before the first account exists. Set up a second factor and store recovery codes offline.

## Privacy and recovery

Immediately save the master key under Server → Storage and backups → Encryption. Store it separately from backups. Without the key a backup cannot be read. Anyone controlling the whole server may access both live data and keys. This is not end-to-end encryption.

Use the built-in backup download and keep an encrypted off-device copy. For a fresh restore, place the original master key in `data/state/keys/master.key` while stopped, then follow the upstream restore instructions. Do not initialize a replacement diary over existing data. The live directory includes sensitive keys and logs.

## Network

The web interface requires Umbrel login. Invitations, native clients and external sign-in flows cannot bypass that login. Sign-in limits can apply to the entire proxy. Update checks may contact GitHub. Leave optional mail, push, AI and photo integrations off unless you understand what data will leave your device.
