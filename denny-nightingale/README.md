# Nightingale on Umbrel

A monitoring dashboard with alerts for metrics and logs

## See your first metrics

1. Install Nightingale from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate and open the app from the dashboard, typically at `https://umbrel.local:17000`.
2. Sign in as `root` with the password under **Default credentials** in Umbrel. This is a Nightingale account. You can change its password in your profile. Umbrel continues to show the original password.
3. Open **Explorer → Dashboards → Nightingale overview**. Select **Last 5 minutes** and turn on automatic refresh. Categraf samples Nightingale every 15 seconds. The CPU and database activity charts need at least two samples. Give them a minute on first launch.
4. To explore the raw data, open **Explorer → Metrics**, select `embedded-tsdb` and run `process_resident_memory_bytes / 1048576`. The result is Nightingale’s resident memory in MiB.

## Try an alert

Under **Alerting → Alert rules**, add a metric rule in the default business group. Select `embedded-tsdb` and use the PromQL expression `go_goroutines > 0` with a duration of zero. Save it without a notification rule. Once the collector is running, check **Alerting → Events** for the test event. Disable or delete this rule after the test.

For real alerts, configure a destination under **Alerting → Media types**, set up a notification rule and attach it to the relevant alert rules. Use a mute for planned maintenance. The example rules in the [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-nightingale) are not installed.

## Connect other systems

The bundled collector reads Nightingale’s own metrics. It has no host filesystem mounts, Docker socket or remote execution agent. To monitor another host, collect its metrics in an accessible Prometheus or VictoriaMetrics server. Open **Integrations → Data sources**, add the server’s LAN address and use **Save & test**. For log queries, connect a supported log store such as Loki or Elasticsearch. Use read-only credentials where possible. Inside the app, `localhost` refers to Nightingale.

Leave **Require Umbrel login** enabled. Only the Umbrel proxy serves the UI. The built-in time series database accepts local connections only. External agents cannot push samples directly through this package. Nightingale checks GitHub for updates. Notification providers and optional AI services receive the data sent to them. AI scripts require a compatible isolation engine. If the Umbrel hostname or port changes, update the site URL under **System → Site** for links in notifications.

## Storage and backups

The package uses the official [Nightingale 9.4.0](https://github.com/ccfos/nightingale/releases/tag/v9.4.0) and [Categraf 0.5.26](https://github.com/flashcatcloud/categraf/releases/tag/v0.5.26) images on AMD64 and ARM64. An isolated setup container provisions the password and dashboard once, before the web server starts. Nightingale uses SQLite, an in-memory cache and a local Prometheus-compatible time series database.

Umbrel app settings let you retain local samples for 7, 15, 30 or 60 days. The default is 15 days. Nightingale can remove older data sooner when stored blocks reach 10 GiB. The write-ahead log, active samples, configuration and alert history use additional storage. Retention changes do not affect connected servers.

For a manual backup, stop the app in Umbrel and copy the entire `data/nightingale` directory. Protect it like a password file. Restore the directory as a unit while the app is stopped. Keep the existing owner and permissions. A restore retains the Nightingale password saved in that backup.

[Documentation](https://n9e.io/docs/) · [Source code](https://github.com/ccfos/nightingale) · [Apache 2.0](https://github.com/ccfos/nightingale/blob/v9.4.0/LICENSE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
