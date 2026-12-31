# motionEye on Umbrel

A motion detection dashboard for network cameras

## First camera

Use the trusted Umbrel HTTPS address and log in as `admin` with the generated app password. Add a **Network Camera**, not a simple browser stream. Use a private, reachable camera on your own network with a dedicated read-only camera account. No port other than the authenticated web UI is published. Do not enable external streaming, remote commands or network mounts. There is no USB device mapping or hardware acceleration. Keep both logins enabled and record only where permitted.

The first start creates an administrator password hash and a random, undisclosed viewer password hash. Your changes in General Settings survive restarts. Umbrel shows only the original password. The administrator can change the viewer password; neither account should be left blank. This version uses the cookie name `user`, so use a separate browser profile if another local service sets a cookie with that name.

## Recordings and recovery

Use the default camera directory under `/var/lib/motioneye`. Set retention and monitor free space. High resolutions and multiple cameras increase processor and storage use. Remote backups or notifications can send media outside your network and are not configured here.

Stop the app before copying or restoring `data/config` and `data/media` together. Keep backups encrypted: configurations can contain camera credentials and recordings may identify people. Preserve ownership 1000:1000, start the same version and verify camera access. The non-root startup creates initial configuration only when missing.
