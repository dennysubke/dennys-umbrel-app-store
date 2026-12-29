# ChirpStack on Umbrel

A LoRaWAN network server for gateways and sensor fleets

Keep Umbrel login enabled. Use admin and the app password shown by Umbrel on first login. The package sets this once with the official set-password command. Later password changes survive restarts.

The regional plan is EU868 only. Use a compatible gateway with the ChirpStack MQTT Forwarder or a separate Gateway Bridge using protobuf and the eu868 topic prefix. Add its EUI in the tenant first. The gateway must use a private tunnel to the Umbrel host loopback listener on TCP 16883. Do not expose this port to the LAN or internet. Configure the forwarder for the local end of your tunnel, username gateway and the separate broker password. An authorized host administrator can obtain the latter privately from the broker environment (GATEWAY_PASSWORD). Never reuse the admin password. Gateway access is limited to EU868 gateway traffic. No Semtech UDP or public MQTT listener is installed. Map views request external map tiles.

Stop the app before backing up all of data together. Keep the database, Redis state, first-run marker and Umbrel app seed together. Protect backups because they include device keys.
