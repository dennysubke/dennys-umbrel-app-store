# Self-Hosted Metrics on Umbrel

A telemetry dashboard for software running on your users’ servers

Open the dashboard through Umbrel. There is no separate administrator account. Configure a consenting test installation with the upstream SDK and point it at this app's HTTPS origin. No telemetry is collected from Umbrel automatically.

The registration endpoint accepts new clients without Umbrel login. Activation and snapshots require signatures from the registering client. Keep access limited to trusted clients. Never expose the dashboard or the admin API directly. For remote clients route only /v1/register, /v1/activate and /v1/snapshot through your own secure proxy. Share only necessary metrics and provide an opt-out.

The dashboard loads scripts, icons and fonts from third-party CDNs. Back up PostgreSQL before upgrades. The SQL migrations under config are from the upstream v1.3.0 release and are distributed under AGPL-3.0 with the accompanying license.
