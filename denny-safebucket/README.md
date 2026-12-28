# Safebucket on Umbrel

A shared file workspace with version history and access controls

Open the app through Umbrel over HTTPS. Sign in with admin@safebucket.local and the app password shown by Umbrel. The built-in notification service writes to local storage rather than sending email. Do not rely on email invitations or password resets.

Stop the app before backing up the state and objects directories together. Retain the original Umbrel recovery material for the storage and authentication keys. RustFS has no public console port.
