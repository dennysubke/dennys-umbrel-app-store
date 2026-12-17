# BitGauge on Umbrel

[BitGauge 0.1.2](https://github.com/leinardi/bitgauge/releases/tag/v0.1.2) measures the network path between your browser and your Umbrel. A local run measures your home network. To include a remote connection, open Umbrel over your VPN. A local run cannot tell you the speed of your internet plan.

## Run a test

1. Install **BitGauge** from Denny’s Community App Store. On the device you want to test, open it from the Umbrel dashboard and sign in to Umbrel if prompted.
2. Select **Quick** for a short run or leave **Standard** selected. On a metered connection, open **Settings** and set a data cap first. The default has no cap.
3. Press **Start test**. Keep the tab visible until both directions finish. Label the result, for example “Kitchen Wi-Fi”. Repeat in another room with the same device and preset.
4. Open **History**, select two results and choose **Compare**. Look at the change in latency during uploads as well as the speed. A large increase can explain dropouts during video calls.

## Results and settings

BitGauge stores history in the browser for the address you used. Switching between HTTP and HTTPS, a hostname and an IP address, or different browsers gives you separate histories. Export JSON before clearing site data or changing devices. Import that file in **History** to restore your runs. CSV is useful for spreadsheets. Review labels, device information and addresses before sharing an export.

On umbrelOS 2.0 or later, the app settings let you rename the test server and choose a default preset. Browser settings and parameters in a shared link can override the default. No BitGauge account, server database or volume is required. Umbrel backups do not include browser history.

## Network and privacy

Umbrel serves the app on port `18487`. The app and its measurement endpoints require Umbrel sign-in. Port `8080` stays on a private Docker network. Keep the service on a trusted LAN or VPN. The container runs as UID and GID 65532 with a read-only filesystem, no Linux capabilities and no external network access.

The test includes your browser, Umbrel’s proxy and the server. On a very fast LAN, CPU or proxy overhead can limit throughput. The displayed client address can be an internal proxy address. Run one test at a time because devices behind the proxy can share the same rate limit. For reliable comparisons use the same Umbrel address each time. The optional third-party client endpoints and Prometheus metrics are disabled.

[Documentation](https://leinardi.github.io/bitgauge/) · [Source and GPL-3.0-or-later license](https://github.com/leinardi/bitgauge/tree/v0.1.2) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
