# Youtarr on Umbrel

A YouTube archive manager with scheduled channel downloads

Sign in with admin and the app password from Umbrel. These credentials are set again at startup. Keep the Umbrel login enabled. No account token from the logs is needed.

Start with a channel you own. Review the quality and retention rules before scheduling downloads. The app has write access to Videos/Youtarr, mounted at /usr/src/app/data. Keep unrelated files elsewhere.

Stop Youtarr and back up data/config, data/images, data/jobs and data/database together with the app secrets. Back up Videos/Youtarr separately. The dedicated MariaDB service is reachable only from the internal database network.
