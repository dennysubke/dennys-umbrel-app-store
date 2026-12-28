# Peekaping on Umbrel

An uptime monitor with response charts and incident alerts

Register the first administrator through Umbrel, name your workspace and create an HTTP monitor for a service you manage. Choose an interval and add a notification channel. Only trusted users should have access because checks originate inside your network.

This package uses the single CPU container with SQLite. It does not expose a Docker socket or grant raw socket privileges. Prefer HTTP or TCP checks. External probes, push callbacks and unauthenticated public status pages may not work through Umbrel login. Telemetry and error reporting are off.

Stop Peekaping before copying or restoring data/monitoring. Preserve ownership and keep the backup private because it contains accounts, check history, monitor settings and notification credentials.
