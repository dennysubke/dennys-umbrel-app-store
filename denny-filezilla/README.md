# FileZilla on Umbrel

A desktop client for transferring files over SFTP and FTPS

## First transfer

Open via Umbrel HTTPS and login. Put copies in Downloads/FileZilla and enter /exchange in Local site. Open Site Manager and choose SFTP. Check the server fingerprint independently before trusting it. Choose Ask for password. Avoid cleartext FTP. Drag a file to the other pane and check Successful transfers. This client is not an FTP server.

## Shared desktop and data

Only grant trusted administrators access. The desktop, clipboard, saved connections and active transfers are shared. Remote servers see the connection from your Umbrel network. Disconnect and clear session details when done. Do not store credentials. No separate desktop port is exposed.

Stop the app before backing up private data/config and Downloads/FileZilla. Protect settings and keys and restore both locations with the same ownership (UID/GID 1000). The writable exchange mount grants access only to the dedicated subfolder of Downloads.
