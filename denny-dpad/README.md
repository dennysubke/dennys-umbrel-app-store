# dpad on Umbrel

A read-only Docker dashboard with live stats and logs

Based on dpad by Sandeep Parekh (https://github.com/spar/dpad)

The Container Monitor interface runs the original, unmodified [dpad v0.42.0](https://github.com/spar/dpad/releases/tag/v0.42.0) in a browser terminal. This independent community package adds Umbrel login, local HTTPS, touch controls and a restricted Docker connection.

## Getting started

Install from Denny's community store and allow a few minutes for the initial build. Open the app from a signed-in Umbrel dashboard, normally at [umbrel.local on port 18282](https://umbrel.local:18282). Trust the device's local HTTPS certificate. No additional account, agent or Umbrel app is needed.

| Key | Action |
| --- | --- |
| 1 | Check container state, ports, CPU and memory |
| 3 | View live usage and history. Press **v** to switch between projects and containers |
| 4 | Browse Compose projects. Press **Space** to expand a project |
| Enter | Follow logs for the selected container or project |
| / | Filter rows or search buffered logs with a regular expression |
| d | Inspect the selected item |
| Esc | Return to the list or clear the filter |
| q | End the session. Select **Reconnect** to start a new one |

On a phone, swipe the bottom toolbar to reach additional keys. Rotate the device or reduce the text size for more columns. The **?** button in the header describes the supported controls. The terminal's own help lists all [upstream shortcuts](https://github.com/spar/dpad/blob/v0.42.0/docs/usage.md), including actions that are unavailable on Umbrel.

## Access and privacy

Only give access to trusted administrators. Logs from any local container may expose credentials or personal data. Keep the app behind Umbrel authentication and avoid publishing it on the internet.

- Only the Umbrel app proxy handles incoming connections. The terminal runs as an unprivileged user on an internal network. It requires a short-lived, single-use ticket for each WebSocket connection. Up to four sessions can be open at once.
- A separate reader with no network access mounts the host Docker socket. This is a powerful host permission even with a read-only mount. The reader constructs new requests for specific read endpoints and exposes only its filtered Unix socket to the terminal.
- The reader removes environment variables, process arguments, arbitrary labels, bind sources, health check output and image build commands from metadata. It passes through live statistics and log content. Initial log history is limited to 2,000 lines per container. Available logs depend on the Docker logging driver.
- Start, stop, restart, removal, pruning, changes to Compose files, container shells, process lists and file access are unavailable. Use Umbrel to manage the apps. The map can show network relationships. Routes that rely on private labels, environment variables or proxy configuration are omitted.
- Sessions, history graphs and filters live in memory. Closing the tab ends the session. The named volume only holds the temporary socket. There is no app database to restore. The monitored apps retain their own logs and data.

## Builds and licenses

AMD64 and ARM64 installations build two minimal images locally. The build verifies SHA-256 checksums for dpad, xterm.js, its Fit addon and JetBrains Mono. Go module versions and checksums are pinned. The browser loads all assets from the device. Source for this wrapper and reader is in [hooks/build](hooks/build). Run `go test ./...` there to check request filtering and session tickets.

The package code is released under [GPL-3.0-only](LICENSE). See the [original notice](NOTICE) and [corresponding dpad source](https://github.com/spar/dpad/tree/f168c8adc749f34914f508a7ed972de2b114e410). The package icon is independent artwork. License notices are available from the help dialog.
