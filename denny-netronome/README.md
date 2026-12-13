# Netronome on Umbrel

A network monitor for speed tests, latency and packet loss

## Run a first test

1. Install Netronome from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate and open the app from the dashboard, typically at `https://umbrel.local:7576`.
2. Sign in as `admin` with the password shown under **Default credentials** in Umbrel. This is a separate Netronome account. The installer creates it once and closes registration before serving the web interface.
3. Open **Speed Test**, select Speedtest.net or LibreSpeed and run one test. Check **Dashboard** for download speed, upload speed and latency. To test a local connection, select iperf3 and enter the address of an iperf3 server on another device. Its usual port is 5201.

The test runs from Umbrel. A phone on Wi-Fi can start a test, but the result measures Umbrel’s connection to the chosen server. Internet tests transfer data to and from that server and can saturate the link. Use **Speed Test → Schedule Manager** to compare busy and quiet hours. Set your time zone under **Settings → Time & Timezone**.

## Investigate a slowdown

- Under **Traceroute → Monitors**, add a router or server you manage. Compare the last hop with the hops along the route. An intermediate router may limit its own replies while still forwarding traffic.
- Under **DNS**, add a resolver, a domain to look up and an interval. Check response times and failed lookups. Configure alerts under **Settings → Notifications**.
- Under **Agents**, add an optional [Netronome agent](https://netrono.me/monitoring/agents/) running on another server to see bandwidth and system charts. This package runs the Netronome server only.
- Use **Settings → Data → Export Results** to download speed tests, packet loss or DNS results in CSV or JSON format. You can restrict the export to specific dates.

## Access and storage

Leave **Require Umbrel login** on. Netronome’s built-in `/public` page and its history API show results without a Netronome sign-in. By default Umbrel protects both routes. A shared results link still requires access to your Umbrel.

The package uses the [official Netronome 0.17.0 image](https://github.com/autobrr/netronome/releases/tag/v0.17.0) on AMD64 and ARM64. The server runs as an unprivileged user on a dedicated Docker network. The image’s `mtr-packet` helper uses `NET_RAW` for ICMP measurements. The app has no host network, Docker socket or directly published ports. In Umbrel’s app settings you can adjust the speed test timeout, initially 60 seconds.

For a manual backup, stop Netronome in Umbrel and copy the entire `data/netronome` folder. Keep the configuration and its private session secret together with the SQLite database (`db/netronome.db`). Restore them together while the app is stopped. A results export omits accounts, schedules and settings.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-netronome) shows Netronome with example measurements. A new installation starts with an empty history. The [speedometer icon](https://github.com/autobrr/netronome/blob/v0.17.0/web/public/pwa-512x512.png) comes from Netronome.

[Documentation](https://netrono.me) · [Source code](https://github.com/autobrr/netronome) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
