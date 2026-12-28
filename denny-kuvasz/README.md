# Kuvasz on Umbrel

An uptime dashboard for service health and TLS certificates

Sign in as admin with the app password shown by Umbrel. Create your first HTTP monitor for a service you operate and choose a suitable check interval. Use addresses reachable from the container. Only monitor services you are authorized to check.

Umbrel login also protects status pages, push endpoints and the API. External clients cannot use these routes directly. Outbound notifications require separate configuration and may share incident details with their destination. No external service is configured by default.

Stop Kuvasz before copying data/postgres. Preserve the PostgreSQL 19 directory and the Umbrel secrets together. Major database upgrades require a planned migration.
