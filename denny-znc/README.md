# ZNC on Umbrel

An IRC bouncer that keeps your chat sessions connected

Open Webadmin through Umbrel. Change the initial password before adding networks. Configure a TLS server under Your Settings and use `admin/network` as your IRC username with the current ZNC password. The IRC-only listener publishes TCP 6831 on the host. It cannot use browser authentication; limit it to trusted networks and do not forward it on your router.

Verify the certificate against `/config/znc.pem` using `openssl x509 -in znc.pem -noout -fingerprint -sha256` from the configuration directory. Never share the PEM file. Keep both listener settings unchanged and back up `data/config` securely while stopped.
