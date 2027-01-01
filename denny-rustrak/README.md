# Rustrak on Umbrel

An error tracker for application exceptions

Sign in as admin@example.org with the generated Umbrel app password. Create a project and submit Sentry envelopes through an authenticated Umbrel session. A DSN alone cannot pass the Umbrel login. Standalone SDKs without this session cannot report directly. Keep session cookies private. Back up data/state with the app stopped. Telemetry is disabled.
