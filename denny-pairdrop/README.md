# PairDrop on Umbrel

[PairDrop](https://github.com/schlagmichdoch/PairDrop) connects your browsers so you can move a photo, a document or a short message between devices. This package runs the [upstream v1.11.3 image](https://github.com/schlagmichdoch/PairDrop/releases/tag/v1.11.3) on AMD64 and ARM64. It needs umbrelOS 2.0 or later and no other app.

## Send your first file

1. Connect both devices to the same home network. Open PairDrop from Umbrel on each one, usually at `https://umbrel.local:3230`. Use the address shown on your own Umbrel. The public PairDrop website has a separate device list.
2. Trust the local Umbrel certificate and sign in to Umbrel in both browsers. There is no separate PairDrop account. Tap your name at the bottom of the screen to make your device easier to recognize.
3. Choose the recipient and select files or drag them onto its icon. Check the sender and filename on the receiving screen before accepting. Keep both tabs open until the download finishes.
4. To send text or a link, right-click the recipient or press and hold its icon on a touchscreen.

Use **Pair your devices permanently** to scan a QR code or enter the six digits on the other device. Pairing is optional on the same network. Each browser stores its own names and pairings. Clearing site data removes them. Enable auto-accept only for devices you trust.

## Connection and privacy

Umbrel serves the interface and helps the devices discover each other through a WebSocket. The browsers exchange content directly over WebRTC by default. The bundled [RTC configuration](config/rtc.json) uses no external STUN or TURN servers. PairDrop has no writable file store, shared folder or database. Received files stay on the receiving device and are outside your Umbrel backups.

Keep **Require Umbrel login** enabled. If you turn it off, anyone who can reach the app can use it and may see nearby devices. Never share your Umbrel password with a guest.

If a browser has no WebRTC support, you can set **WS_FALLBACK** to **true** in the app settings. In that mode your Umbrel can read the content of relayed transfers. The option starts off. It does not repair an existing WebRTC connection blocked by Wi-Fi isolation. Try the main Wi-Fi network on both devices and check that your browser and VPN allow local peer connections. A pairing code cannot open a route between disconnected networks.

## Package details

Umbrel handles HTTPS and authentication on port 3230. The signaling service listens on port 3000 on an isolated Docker network. It runs as UID and GID 1000 with a read-only filesystem and a read-only configuration mount. The application starts directly with Node.js. The image is pinned to the upstream multi-platform digest.

[Upstream hosting guide](https://github.com/schlagmichdoch/PairDrop/blob/v1.11.3/docs/host-your-own.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
