# LogTide on Umbrel

[LogTide](https://logtide.dev) brings application logs, distributed traces and service metrics into one dashboard. You can follow a request across services, identify a slow database call and set an alert for a spike in errors.

## First use

1. Install **LogTide** from Denny’s Community Store and open it through Umbrel. The standard local address is [https://umbrel.local:18956](https://umbrel.local:18956). Use the actual hostname of your Umbrel if it differs. The first launch initializes TimescaleDB and runs migrations.
2. Sign in as **umbrel@logtide.local** with the password under **Default credentials** in Umbrel. The account is created on the first start. The address is a local login name. If you change your password in LogTide, Umbrel keeps showing the original one.
3. Enter an organization name and a project name. Select **Create workspace** and copy the write key while it is visible. You can issue another key in the project settings under **API keys**. Give each sender its own write key so you can revoke it independently.
4. Connect an application, a log forwarder or an OpenTelemetry collector. The dashboard starts empty. LogTide cannot read the host Docker socket or collect logs from your other Umbrel apps by itself.

Keep **Require Umbrel login** on. If you run a private instance, turn off **Allow sign-ups** under **Instance admin → Settings** before sharing access. Keep LogTide authentication enabled too. Status pages, dashboard queries and management routes require an Umbrel session in this package.

## Send a first log

Use a machine that resolves your Umbrel hostname and trusts its HTTPS certificate. For a local Umbrel certificate, install the Umbrel CA on the sender or supply it to curl with `--cacert /path/to/umbrel-ca.crt`. In Bash, enter the write key at the hidden prompt.

```bash
read -rsp 'Project write key: ' LOGTIDE_KEY
printf '\n'
printf 'X-API-Key: %s\n' "$LOGTIDE_KEY" | curl --fail-with-body --silent --show-error \
  --header @- --header 'Content-Type: application/json' \
  --data '{"logs":[{"service":"weather-station","level":"info","message":"First reading received"}]}' \
  'https://umbrel.local:18956/api/v1/ingest'
unset LOGTIDE_KEY
```

Look for `"received":1` in the response. In **Logs**, select the project and filter by the service `weather-station`. A 401 response usually means the key is missing, invalid or revoked. If a browser login page comes back, check the exact path and use POST.

## Connect a sender

Use the same HTTPS origin as the dashboard and send the write key in the `X-API-Key` header. Avoid putting keys in URLs. Only these ingestion paths accept submissions without an Umbrel session.

| Input | POST path |
| --- | --- |
| LogTide JSON batches | `/api/v1/ingest` |
| Single log or Fluent Bit stream | `/api/v1/ingest/single` |
| OpenTelemetry logs | `/v1/otlp/logs` |
| OpenTelemetry traces | `/v1/otlp/traces` |
| OpenTelemetry metrics | `/v1/otlp/metrics` |

For OpenTelemetry use OTLP over HTTP and configure each signal’s full URL. The three OTLP paths also work with an additional `/api` prefix. A collector using the standard `/v1/logs` suffix needs the explicit LogTide paths above. There is no separate gRPC listener. Avoid sending credentials, request bodies or personal information that you do not need.

## Settings and storage

- New organizations start with 30 days of log retention. You can select a different default in the Umbrel app settings. Adjust existing organizations in LogTide’s retention settings. Cleanup runs periodically. Monitor free disk space because ingestion volume, indexes, metrics and backups also affect storage.
- Email is optional. For invitations, alerts or recovery, configure the SMTP server, port, authorized sender and any required credentials in Umbrel. Use a dedicated SMTP password. For password recovery, change the local login address to a mailbox you can access.
- The API and worker share local storage for source maps and IP enrichment data in `data/logtide`. TimescaleDB keeps accounts, keys, logs and queued work under `data/postgres`. Stop LogTide before a manual filesystem backup. Preserve both directories and your Umbrel recovery material. Protect backups as sensitive data.
- The worker may download GeoLite2, IPsum and NetAPI reputation data. Configured uptime checks, notifications and integrations can also contact other hosts. Use trusted destinations.

## Package details

This package follows the [PostgreSQL-only queue configuration](https://github.com/logtide-dev/logtide/blob/8a3a6c52cbe6243c5083b31b8293114b1d9baef7/docker/docker-compose.simple.yml) with separate LogTide 1.9.2 API, worker and frontend services. TimescaleDB 2.32.3 runs on PostgreSQL 16 on an internal network. Nginx routes the UI, API and live WebSocket traffic through one Umbrel port. Images are pinned by multi-platform digest for AMD64 and ARM64. The database password and API secret are independently derived per installation.

[LogTide documentation](https://logtide.dev/docs/) · [Upstream source and AGPL license](https://github.com/logtide-dev/logtide) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
