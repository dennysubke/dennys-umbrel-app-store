# Prometheus on Umbrel

[Prometheus](https://prometheus.io/) collects metrics from HTTP endpoints and stores time series locally. This community package ships the [official Prometheus 3.17.0 image](https://hub.docker.com/r/prom/prometheus) for AMD64 and ARM64.

## First query

1. Install **Prometheus** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Leave **Require Umbrel login** on. There is no separate Prometheus password.
2. Open the app from your dashboard, normally at [umbrel.local:18623](http://umbrel.local:18623). Wait about 15 seconds. In **Query**, type `up` and click **Execute**. The first result should show `1` for the Prometheus server itself.
3. Choose **Graph** and try `process_resident_memory_bytes{job="prometheus"} / 1024 / 1024` to see its memory use in MiB. More history appears as samples accumulate.

## Monitor other services

Prometheus needs a metrics endpoint on each service you want to monitor. For host statistics, run an exporter such as [Node Exporter](https://prometheus.io/docs/guides/node-exporter/) on that machine. This package has no host agent or automatic network scan.

1. Make a dedicated folder in Umbrel Files, for example `Monitoring`.
2. Save the following as `targets.yml` at the top level of the folder. Replace the sample address with an exporter you control. Use a LAN address or a DNS name the container can resolve. The default request is HTTP on `/metrics`. Loopback refers to Prometheus itself.

   ```yaml
   - targets: ["nas.home.arpa:9100"]
     labels:
       service: storage
   ```

3. Open Prometheus settings in Umbrel and select that folder under **Monitoring files**. Confirm the change. The app restarts when the folder changes.
4. Open **Status → Target health** to check the endpoint. Query `up{job="exporters"}`. A value of `1` means the last scrape succeeded. A value of `0` means it failed. Expand the target to see details.

Add more addresses to the list or use separate groups for different labels. For HTTPS, put `__scheme__: https` under `labels` and use a certificate trusted by Prometheus. For a different endpoint, set `__metrics_path__`. Redirects are disabled for this job.

## Optional files

Use a private folder with trusted writers only. Files are mounted read-only at `/etc/prometheus/extra`. Prometheus watches for changes, with a 30-second fallback for file discovery and a 30-second check for rule changes. Allow another 15 seconds for collection or evaluation.

| Top-level filenames | Contents |
| --- | --- |
| `targets*.yml`, `targets*.yaml`, `targets*.json` | [File-based discovery](https://prometheus.io/docs/guides/file-sd/) for the exporters job |
| `rules*.yml`, `rules*.yaml` | [Recording](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) or [alerting](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) rule groups |
| `alertmanagers*.yml`, `alertmanagers*.yaml` | Optional external Alertmanager destinations in file discovery format |

For example, save this as `rules.yml` to record the number of reachable targets by job.

```yaml
groups:
  - name: Availability
    rules:
      - record: job:targets:up
        expr: sum by (job) (up)
```

Check **Status → Rule health**, then query `job:targets:up`. Use `promtool check rules rules.yml` before adding custom rules. If a broken rule file prevents startup, move it out of the selected folder and start the app again. Disconnecting the folder restores self-monitoring and the bundled rules. Existing samples remain subject to retention.

## Alerts

**Alerts** displays two built-in checks. **TargetDown** fires after two minutes of failed scrapes. **SlowScrape** fires when successful scrapes take over eight seconds for five minutes. The scrape timeout is ten seconds. Both checks ignore samples that are at least one minute old, so a failed scrape from a removed target cannot keep an alert active for the full query lookback period.

Notifications require a separate [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/). No destination is configured at install. To forward alerts to a trusted Alertmanager on your private network, put its address in `alertmanagers.yml`. By default this sends alert details over HTTP.

```yaml
- targets: ["alerts.home.arpa:9093"]
```

## Privacy and storage

- Keep the UI and API private. Anyone with access can inspect metrics, labels and targets. Writers to the chosen folder can direct network requests, change rules and forward alert details. Keep credentials out of labels. See the [security model](https://prometheus.io/docs/operating/security/).
- The web service runs as UID 1000 on a separate Docker network with a read-only root filesystem, dropped capabilities and privilege escalation disabled. Only Umbrel exposes the app. Port 9090 stays inside the app. There is no Docker socket or direct host access. The admin API, HTTP lifecycle controls and remote write receiver are disabled.
- The database lives under `data/tsdb`. [Retention](https://prometheus.io/docs/prometheus/latest/storage/) uses 15 days or 5 GiB, whichever is reached first. Block cleanup is asynchronous. Leave extra space for recent data, compaction and the write-ahead log. Use local storage. Stop the app before copying the database and back up your selected folder separately.
- The gallery shows the actual Prometheus interface with sample exporters. New installations start with the local Prometheus target only.

[Upstream source and Apache 2.0 license](https://github.com/prometheus/prometheus/tree/v3.17.0) · [Package issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
