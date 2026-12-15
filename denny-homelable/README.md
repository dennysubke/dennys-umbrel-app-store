# Homelable on Umbrel

[An interactive map and device inventory for your homelab](https://github.com/Pouzor/homelable)

## Get started

Open **Homelable** from your Umbrel dashboard, usually at `https://umbrel.local:8842`. Sign in as **admin** with the password shown under **Default credentials** in Umbrel. The login page mentions an environment file. Umbrel supplies the credentials automatically on each start.

When you first open an empty canvas, Homelable shows sample devices. These are examples. They do not represent equipment found on your network.

1. Add your router, a switch and your Umbrel to the network canvas. Drag between their connection points and save the layout.
2. Open **Device Inventory** to review devices and add hardware details or notes. Reuse an existing device when drawing it on another canvas.
3. For physical hardware, create a **Rack** canvas, add a rack and place devices in it. Save the rack after linking ports.
4. Use **Documentation** to keep a maintenance checklist or recovery instructions next to the relevant devices.

## Connectivity

Use the HTTPS address in the dashboard for live updates. The app allows the local Umbrel hostname and port for its status WebSocket. A different browser origin can prevent live updates. Homelable handles sign-in for the web interface and API. Keep the app on a trusted network and treat any read-only sharing links as secrets.

The app starts with no network ranges selected. Monitoring depends on which devices and services the container can reach. Docker bridge networking limits local discovery, especially MAC addresses and some multicast devices. The app runs without host networking, raw socket capabilities or access to the Docker socket. The optional MCP server is not installed. No other Umbrel app is required.

## Storage and recovery

Back up the complete `data/homelable/` directory in the app's data folder while Homelable is stopped. It includes the SQLite database, uploaded files and saved configuration. Restore that directory with the app stopped, keeping ownership and permissions intact. An exported diagram alone does not include the full inventory and uploaded files.

## Links

- [Homelable features](https://github.com/Pouzor/homelable/blob/v3.8.0/FEATURES.md)
- [Release notes](https://github.com/Pouzor/homelable/releases/tag/v3.8.0)
- [Report an Umbrel packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
