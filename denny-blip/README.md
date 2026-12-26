# Blip on Umbrel

An internet speed test that measures lag under load

Open **Blip** in Umbrel or visit [the local dashboard](https://umbrel.local:18648/) using your own Umbrel hostname. Trust your Umbrel home network certificate and keep **Require Umbrel login** on. No additional account or API key is needed. Everyone who can open the app can run or stop a test, export shared results and delete individual entries.

## Run a test

Choose a mode and select **Start test**. For a useful baseline, pause large downloads and backups first. The original [Blip CLI](https://github.com/picogeeks/blip) measures the internet connection from its container on Umbrel. Your phone only operates the dashboard. VPN routing, other traffic and the capacity of your Umbrel can affect the measurements.

| Mode | Target time per direction | Transfer target per direction |
| --- | ---: | ---: |
| Quick | 4 seconds | 100 MB |
| Standard | 8 seconds | 1 GB |
| Bufferbloat | 12 seconds | 2 GB |

The two directions run in sequence. Probes, retries, traffic in flight and protocol overhead add to these figures. Allow several gigabytes for a longer test and avoid running on a metered connection. On a fast line a transfer can reach its limit before the test has enough samples. For a more reliable reading, use a longer mode. Blip runs one test at a time and never starts one on a schedule. Closing the tab leaves a running test active. **Stop test** cancels it.

## Read and keep results

**Overview** shows the latest result and up to 20 recent tests. In **Quality**, compare idle ping with delay during each transfer. Large increases can explain interrupted calls or lag in games. The Blip score ranges from A+ to F. Missing measurements appear as a dash. The 95th percentile (p95) helps reveal brief delays. **History** opens individual readings and exports all results to CSV or JSON. Use **Delete result** on a reading to remove it.

The community dashboard starts the unmodified Linux binary with privacy mode and native history disabled. It saves measured values, ratings, test mode and UTC time in `data/history/tests.sqlite`. Dates are shown in the browser's local time. No IP, ISP, interface name, gateway address or location is stored. To back up manually, stop Blip and copy the history directory. Restore it with the app stopped. Export files are for analysis.

Tests use external providers. Cloudflare handles the main speed test and network metadata, including STUN packet loss when available. Depending on reachability, Blip can use IPinfo for metadata, Hetzner for downloads and Postman Echo for uploads. These services can see your public IP address. Restricted UDP can affect loss measurements. The app does not require host networking, raw socket capabilities or access to Docker.

## Installation and updates

The package uses a pinned multi-architecture Python image with a small standard-library web server. At first startup it fetches the [official 0.11.1 release](https://github.com/picogeeks/blip/releases/tag/v0.11.1) for AMD64 or ARM64 from GitHub. It checks the SHA-256 digest before execution and rechecks the cached file on each start. The replaceable cache is excluded from backups. Install updates via Umbrel.

If startup fails, check access to Docker Hub, GitHub and GitHub release assets. If a test fails, check DNS and internet access on Umbrel. Previously saved readings remain available. A failed or cancelled test creates no reading.

[Upstream documentation](https://github.com/picogeeks/blip/tree/v0.11.1) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
