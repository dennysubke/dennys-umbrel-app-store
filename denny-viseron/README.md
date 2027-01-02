# Viseron on Umbrel

A local video recorder for your network cameras

## First login

Leave **Require Umbrel login** on, trust the local HTTPS certificate and open [Viseron](https://umbrel.local:6971/) using your Umbrel hostname. Wait for the internal database to initialize. Create the first Viseron account with a unique password. There is no preset administrator password.

## Connect a camera

1. In **Settings → Configuration**, keep the `webserver` and `storage` sections. Add a camera using the [FFmpeg guide](https://viseron.netlify.app/components-explorer/components/ffmpeg). Use a dedicated read-only camera account. Never publish your configuration or stream address.
2. Choose a low-resolution stream first. Save the configuration, restart Viseron and check the camera state and logs. Configure a trigger such as motion detection for event recording. No camera or automatic discovery is configured at installation.
3. Review the event retention policy. Seven days is an age limit, not a disk quota. Continuous recording, snapshots and other outputs need their own limits. Monitor free space and CPU load. Only record areas you are entitled to monitor.

## Storage and hardware

Stop the app before copying the whole app data directory. Keep `data/config` with its PostgreSQL database and user settings together with `segments`, `snapshots`, `thumbnails`, `event_clips` and `timelapse` under `data`. Restore all folders while stopped, preserving ownership. Protect backups as private data.

The [3.7.0 image](https://hub.docker.com/r/roflcoopter/viseron) selects the standard AMD64 or AArch64 variant. No GPU, USB accelerator, host network, extra published ports or privileged mode is used. Use the web interface through Umbrel rather than direct camera relay ports. See the [release notes](https://github.com/roflcoopter/viseron/releases/tag/v3.7.0).
