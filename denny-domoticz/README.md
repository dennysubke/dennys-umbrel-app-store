# Domoticz on Umbrel

A home automation hub for sensors, switches and scenes

## First login

Leave **Require Umbrel login** enabled. Trust your Umbrel HTTPS certificate and open [Domoticz](https://umbrel.local:6972/) using your local Umbrel hostname. Sign in as `admin` with the initial password displayed by Umbrel. Set a new password and save it privately. The initial value only applies when the database is first created. Changing it in Domoticz does not update the value displayed by Umbrel.

## Start with a scene

1. Open **Scenes** and create a scene with a recognizable name. An empty scene lets you explore the interface without controlling any physical device.
2. Open **Setup → Hardware** to add your network gateway or broker. Use its LAN address, not localhost. Select the devices you need under **Setup → Devices**.
3. Add a noncritical device to the scene and verify its action before adding a timer. Review the time zone and location settings before relying on schedules.

## Network and storage

No USB devices, host network, inbound integration ports or Docker socket are exposed. Local broadcast discovery may not work. External clients cannot bypass the Umbrel login. Use the Umbrel proxy for HTTPS. Only connect trusted devices and do not install untrusted scripts or plugins.

Stop Domoticz before backing up `data/userdata`. This maps to `/opt/domoticz/userdata` and contains the database, preferences and scripts. Restore while stopped with ownership intact. Back up before removing or updating the app. Use Community Store updates rather than the in-app updater.

See the [2027.1 sources](https://github.com/domoticz/domoticz/tree/2027.1) and [container documentation](https://github.com/domoticz/domoticz-docker).
