# Sharry on Umbrel

A file sharing service with expiring links and download limits

Open Sharry through the secure Umbrel address. Use admin and the app password shown in Umbrel. This fixed account is managed through the package, not the Sharry password form. Registration is disabled.

Links use the device domain and HTTPS. The Umbrel login also applies to downloads and upload aliases. This is a private installation, not an anonymous public drop box.

Stop Sharry before backing up the entire data/db folder. It holds the embedded H2 database, including uploads. Restore the folder to the same Umbrel with its original ownership while Sharry is stopped.
