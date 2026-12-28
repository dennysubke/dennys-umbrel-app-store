# FileSync on Umbrel

A direct way to share files between browsers on your local network

Use two trusted devices with secure access to the same Umbrel. Open FileSync on each, then share the full room link privately. Keep the sender connected until downloads finish. Never share your Umbrel password to invite a guest.

Devices must be able to establish a direct WebRTC connection. Client isolation or restrictive firewalls may prevent transfers. No host networking or relay ports are needed. The local adapter advertises an empty ICE server list instead of pointing clients at a nonexistent relay.

Preferences stay in the browser. The service uses a stable Umbrel-derived signing key. File contents are never stored on Umbrel by this app. A restart interrupts active sessions; start a fresh room to reconnect.
