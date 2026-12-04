# OpenSpeedTest on Umbrel

A browser speed test for your local network

Install **OpenSpeedTest** from Denny’s Community Store. On the device you want to test, open the app from your Umbrel dashboard or visit `http://umbrel.local:3048`. Use your Umbrel’s hostname if you have changed it. Sign in to Umbrel if prompted, then press the blue **Start** button. Leave the tab in the foreground until both graphs finish.

Download and upload show how fast data travels from your Umbrel to this device and back, in megabits per second. Ping measures round-trip delay in milliseconds. Jitter shows how much that delay varies. For a Wi-Fi comparison, connect your Umbrel by Ethernet and repeat the test on the same device in different rooms. A local test measures the path to your Umbrel. To measure a remote link, the client and the server must be on opposite ends of that link.

The app needs no separate account and keeps no server-side result history. Read the results in the app. Selecting the results link opens an external OpenSpeedTest page with the measurements. To test latency on its own, open `http://umbrel.local:3048/?Test=Ping`.

[OpenSpeedTest source](https://github.com/openspeedtest/Speed-Test) · [Official server image](https://hub.docker.com/r/openspeedtest/latest)
