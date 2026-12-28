# Comic Library Utilities on Umbrel

A comic library manager for reading and editing archives

Open the app through Umbrel. Use owner and the generated app password. Complete Guided Setup with /data as the library folder. The app has its own writable collection, not access to your entire home directory. Open the library folder in the file manager and upload CBZ or CBR files there. Keep original archives separately.

The web container is on an internal network. Only the authenticated app proxy connects it to Umbrel. Remote metadata, downloads and external sign-in providers are not supported. No Docker socket or direct OPDS port is exposed. Use the web reader rather than a client that cannot complete Umbrel login.

Stop the app before copying the entire data directory. Restore it with the original permissions and the same Umbrel secrets. The config directory includes the database and user accounts. Comics and incoming archives are stored separately from the thumbnail cache.
