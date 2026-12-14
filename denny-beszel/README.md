# Beszel on Umbrel

A lightweight server monitor with Docker stats and alerts

## First sign-in

1. Open Beszel from Umbrel. Use the local HTTPS hostname on your Umbrel certificate, usually `https://umbrel.local:18090`. Trust the Umbrel certificate on your device.
2. Sign in as `admin@umbrel.local` with the password under **Default credentials** in Umbrel. Beszel handles authentication so remote agents and API clients can connect. Keep the hub on a trusted network.
3. Select **Umbrel** to open its charts. The first readings can take up to two minutes. Leave the app running for a few minutes to see trends.

Beszel creates two separate accounts with those initial credentials. To change both passwords, sign in to the PocketBase administration page at `/_/` on the same origin. Edit the admin record under **users**, then the separate account under **Superusers** in settings. Changing one leaves the other unchanged. Umbrel continues to display the original password.

## Alerts and additional machines

Select the bell next to a system to choose thresholds and durations. Under **Settings → Notifications**, enter a real destination and test delivery. Email requires SMTP in PocketBase. Push and webhook services receive the alert content you send.

Choose **Add System** for another machine. Install its agent using the instructions in Beszel. Keep its token private. For outbound WebSocket connections the remote machine must resolve the hub hostname and trust its HTTPS certificate. Alternatively, let the hub reach the remote agent over SSH on a trusted network.

The bundled agent uses `/beszel_socket/beszel.sock` as its Host / IP. If you delete its system entry, use **Add System** with this exact path to add it back. The pairing step runs once and preserves renamed systems, extra hosts and changed passwords on restart.

## What the app can access

- The hub is reachable through Umbrel's HTTPS proxy. Its private key and database stay in `data/hub`. The agent receives only the public key in `data/pair` and keeps its identity in `data/agent`.
- The local agent shares the host network namespace for interface counters and network probes. It listens on a private Unix socket only. Grant access to trusted users. Network checks can reach local services. The package requires no privileged mode or host PID namespace.
- The isolated metrics service mounts `/var/run/docker.sock`. This is a powerful host permission even when mounted read-only. The service has no network interface beyond loopback. It accepts only engine version, selected host information, container summaries and one-shot statistics through a private socket. It rebuilds each GET request and filters the response. Hub and agent have no direct Docker socket mount.
- Container log and inspection endpoints are disabled, including for remote agents. Local image update checks are off. Set `BESZEL_AGENT_EXCLUDE_CONTAINERS` in Umbrel's app settings to omit selected containers from future samples. Existing history is retained. The app does not request raw disk access for SMART data.
- The agent and Docker filter use separate disposable socket volumes. Neither service publishes a TCP port. CPU, memory, disk, temperature and network readings depend on the interfaces and sensors exposed by the host.

## Backup and restore

Stop Beszel and back up the entire `data` folder together. It contains credentials, private keys, agent identity, history and the pairing marker. Protect your backup. Restore all three subdirectories together with their original permissions while the app is stopped. The hub's own backup covers only the hub. No other Umbrel app is required.

[Source](https://github.com/henrygd/beszel) · [Getting started](https://beszel.dev/guide/getting-started) · [User accounts](https://beszel.dev/guide/user-accounts) · [Notifications](https://beszel.dev/guide/notifications) · [MIT license](https://github.com/henrygd/beszel/blob/v0.21.2/LICENSE)
