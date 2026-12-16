# Scrutiny on Umbrel

[Scrutiny 0.11.0](https://github.com/AnalogJ/scrutiny/releases/tag/v0.11.0) tracks drive temperatures, power-on hours and SMART attributes. It compares readings with manufacturer thresholds and observed failure rates. A drive can fail without a SMART warning. Keep an independent backup of important files.

## First run

1. Open Scrutiny in Umbrel and sign in to Umbrel if prompted. The default local address is `https://umbrel.local:18485`. Use the LAN certificate provided by your Umbrel. Scrutiny has no separate dashboard password.
2. Allow a few minutes for InfluxDB to initialize and the collector to finish its first scan. Refresh the dashboard and select a drive to inspect its attributes. Temperature history builds up over subsequent scans.
3. Scrutiny scans again six hours after each pass. Restart the app in Umbrel after plugging in, removing or replacing a drive. A restart also triggers a fresh reading. Scans can wake sleeping disks.

## Which drives appear?

| Connection | What to expect |
| --- | --- |
| Internal NVMe | Scrutiny checks controller nodes such as `/dev/nvme0`. One controller can serve multiple namespaces. |
| SATA, SAS or USB | Whole disks such as `/dev/sda` are candidates. The drive, controller and any USB bridge must support SMART passthrough. |
| SD, eMMC, virtual or hardware RAID | These may expose no SMART data. This package excludes partitions, loop devices and special RAID control nodes. |

An empty dashboard is possible even on a working Umbrel. Check the collector logs in Umbrel for detection errors. If you have shell access, run `sudo docker exec denny-scrutiny_collector_1 smartctl --scan` to see the devices visible to the collector. You can run `sudo docker exec denny-scrutiny_collector_1 /opt/scrutiny/bin/scrutiny-collector-metrics run` to collect another sample.

If a USB bridge needs an explicit type, stop the app and edit `data/collector/collector.yaml` in the app's data directory. For example, use the following only for a SAT-compatible bridge after verifying the device name. Restart the app to apply the change.

```yaml
version: 1
devices:
  - device: /dev/sda
    type: sat
```

See the [collector configuration](https://github.com/AnalogJ/scrutiny/blob/v0.11.0/example.collector.yaml) for more options. Linux may change device names when drives move. An override cannot make a controller pass commands it does not support.

## Notifications and data

On first launch the dashboard shows warnings locally. To send alerts, stop Scrutiny, create or edit `data/web/scrutiny.yaml` and set `notify.urls` using the [notification examples](https://github.com/AnalogJ/scrutiny/blob/v0.11.0/example.scrutiny.yaml). Use `version: 1` for a new file. Set `notify.upload_period` to `6h` if you want to specify the expected interval explicitly. Restart the app. A notification service can receive drive identifiers and health information. Keep the configuration and access tokens private.

| Path under the app's data root | Contents |
| --- | --- |
| `web/` | SQLite device inventory, dashboard settings and optional scrutiny.yaml |
| `collector/` | Optional collector.yaml, mounted read-only and separate from web settings |
| `influxdb/` | Measurement history and InfluxDB metadata |
| `influx-config/` | InfluxDB configuration |

Stop the app before a manual backup. Copy all four directories together, preserve ownership and keep your Umbrel recovery information. The database password and token are derived separately from your Umbrel seed. Restoring the database with a different seed requires matching credentials.

## Access and isolation

Only the Umbrel HTTPS gateway serves the dashboard and API. InfluxDB is on a private network shared with the web service. The collector can reach the web API on its own internal network. No container publishes a host port or mounts the Docker socket.

On startup, Umbrel renders the device list from `exports.sh` into a Compose extension. Only the collector receives the selected devices with Docker read permission, read-only udev metadata and `SYS_RAWIO` for SMART. When an NVMe controller is present the collector also needs `SYS_ADMIN`. These are powerful privileges. Read permission still permits low-level drive queries. The collector runs with a read-only root filesystem and no other Linux capabilities. The web service runs as UID 1000 with all capabilities dropped.

[Upstream source and MIT license](https://github.com/AnalogJ/scrutiny/tree/v0.11.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
