# Bugsink on Umbrel

A self-hosted error tracker for applications using Sentry SDKs

Open Bugsink through Umbrel and sign in as admin@example.invalid using the app password shown by Umbrel. Change your password after the first login. Single-user mode is enabled. No outgoing email service is configured, so keep your password safe.

The web interface stays behind Umbrel login. Positive project ID prefixes under /api/ accept SDK traffic using the project key without an Umbrel session. The management API remains behind Umbrel login. Only use this on a trusted network where clients can resolve your Umbrel hostname and validate its HTTPS certificate. Keep connection strings private and scrub secrets and sensitive data in your SDK before sending events.

Set retention limits per project. Back up the data directory with Bugsink stopped. Phone-home reporting is disabled. See the upstream PolyForm Shield license and separate terms for enterprise features before use.
