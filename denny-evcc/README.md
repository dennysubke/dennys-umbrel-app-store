# evcc on Umbrel

A solar-aware charging controller for electric vehicles

## First charge

Open evcc from Umbrel and create a separate administrator password. Name the site, then configure the grid meter, solar production and charging point. For a dry run select the built-in demo devices. Save and restart from the wizard. Check direction, units and readings against the meter before enabling automatic control. Keep the installation limits set by your electrician. This app is not a safety device.

## Compatibility

Use reachable LAN addresses. Only the authenticated web UI is exposed. Multicast discovery, incoming OCPP, EEBus, broadcast meters, direct USB and host networking are not part of this package. The app can contact GitHub for updates. Integrations may contact vendors, require accounts, paid sponsorship or tariffs. Check compatibility and costs before choosing one. The UI can control charging, so restrict Umbrel access accordingly.

## Backup and recovery

Stop the app before copying `data/state` including the SQLite database and sidecars. Keep backups private because integrations may store credentials. Restore the complete folder while stopped, preserve permissions, start the app and check device readings before resuming automation.

[Documentation](https://docs.evcc.io/) · [Source and release](https://github.com/evcc-io/evcc/releases/tag/0.321.1)
