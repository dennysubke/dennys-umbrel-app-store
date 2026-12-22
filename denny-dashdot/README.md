# Dashdot on Umbrel

Open Dashdot in Umbrel and keep **Require Umbrel login** enabled. Dashdot uses your Umbrel session. There is no second account or setup wizard. When opening the dashboard directly, use [https://umbrel.local:28401](https://umbrel.local:28401) with your Umbrel hostname and trust its local HTTPS certificate.

## Read the charts

- Give the line charts a few seconds to fill in. **Show All Cores** switches between the average and separate CPU graphs. **Split View** compares drives when more than one is present.
- The storage widget refreshes once a minute by default. Hover over the chart to see its figures. An unrecognized mount can show up as unavailable. Check the agent's startup report before changing any drive mappings.
- The arrows show current traffic on the default network interface. Dashdot uses local counters. This package supplies a local file with zero reference speeds and hides the benchmark fields so the agent never starts an external bandwidth test.
- The dashboard keeps recent samples in memory. Restarting clears these samples. Your browser remembers the theme and view switches.

## Settings and backups

Dashdot expands `data/config/dashdot.yaml` on first launch. Stop the app before editing the file, then start it again. Back up the entire `data/config` folder. This is the only persistent application state.

For example, set `cpu.temps.enabled` to `true` if your processor exposes temperature sensors. Use `network.use_interface` to select a different interface and `storage.devices` to adjust the drive list. Use the actual host mount paths from the agent's report. The web service controls its own server settings. The package overrides the speed test source and hides the external speed and public IP fields.

### If a drive shows no usage

Look for **Storage** in the agent log. For a drive that Dashdot detects but cannot match to its filesystem, edit the existing drive entry in `storage.devices`. Set `mounts` to the exact paths reported for that drive, for example `mounts: [/data]` if the report lists `/data` on that disk. Avoid assigning the same filesystem to several drives.

If you run umbrelOS in a container, the root filesystem may be an overlay with no matching physical device. To see the overlay in **Split View**, add the following item to the existing `storage.devices` list, keeping the other entries. Replace `/` with the reported path when measuring another virtual filesystem.

```yaml
- id: GuestVolume
  virtual: true
  mounts: [/]
```

Dashdot excludes virtual entries from the combined disk chart. [Upstream storage troubleshooting](https://getdashdot.com/docs/faq).

## Host access

The collector runs with full host privileges and shares the host PID namespace. It uses this access to read host mount points, drive details, sensors and interface counters. Treat the collector image and its configuration as trusted system software. Install only on a trusted device.

The agent has no Docker network connection or published port. Its only listener is a Unix socket on a dedicated volume. The web service reads that socket, runs as UID 1000 with a read-only root filesystem and has no Linux capabilities. Only the Umbrel proxy shares its private network. The optional HTTP integrations and cross-origin access are disabled. Neither service mounts the Docker socket or the host root.

Use Umbrel to update both services together. They use the same pinned upstream image for AMD64 and ARM64.

[Project](https://github.com/MauriceNino/dashdot) · [Configuration](https://getdashdot.com/docs/configuration) · [Agent and web separation](https://getdashdot.com/docs/installation/hardened) · [Release notes](https://github.com/MauriceNino/dashdot/releases/tag/v8.0.0) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
