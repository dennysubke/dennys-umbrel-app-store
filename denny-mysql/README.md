# MySQL with phpMyAdmin on Umbrel

A MySQL database with a browser-based SQL editor

Trust the Umbrel HTTPS certificate and sign in to Umbrel. Open phpMyAdmin and use the studio username and the initial password from the app details. Select studio in the sidebar to create tables or import SQL. Only import trusted files.

The MySQL server is on a private network. The studio account has privileges only on its own schema. Root is local to the database container and is not available in phpMyAdmin. No external database clients or other servers are supported.

Export SQL before changing tables. Stop the app before copying its data directory for a full backup. Browser sessions are temporary.
