# Jitsi Meet on Umbrel

Host video calls in your browser. This package runs the web app, Prosody, Jicofo and Jitsi Videobridge on your Umbrel. Even two-person calls use the bridge, so both clients need to reach it.

## Make your first call

1. Open **Jitsi Meet** from the Umbrel dashboard, usually at [umbrel.local:18945](https://umbrel.local:18945). Trust your Umbrel's HTTPS certificate on each device before using the camera or microphone.
2. Enter a unique room name, select **Start meeting**, allow access to the devices you want to use, enter a display name and select **Join meeting**.
3. When asked to wait for a moderator, choose **Log-in**. Use **host** and the **Jitsi Meet app password** shown in Umbrel. The display name is independent of the login.
4. Copy the invitation link to your guests. On the same network, they can join the active meeting with a display name. If a guest arrives first, they wait for a moderator. Never send anyone your Umbrel credentials or the host password.
5. For a private conversation, turn on the lobby or set a meeting password in the security options. Use **End meeting for all** when you are finished.

The welcome page is accessible to anyone who can reach the app. Jitsi checks the host account to start a room. Enabling **Require Umbrel login** adds another sign-in step for everyone, including guests.

## Network and troubleshooting

| Connection | Default | Purpose |
| --- | --- | --- |
| HTTPS and secure WebSockets | TCP 18945 | Browser, invitations and signalling through Umbrel |
| Jitsi Videobridge | UDP 18946 | Audio, video and shared screens |

- **No camera or microphone** — Check certificate trust and browser permissions. Reopen the link over HTTPS using the name on the certificate.
- **The room opens but media never arrives** — Check that devices can reach Umbrel on UDP 18946. Guest Wi-Fi isolation and restrictive firewalls can block calls. There is no bundled TURN relay.
- **Several network interfaces or a changed IP** — Restart the app to detect the current IPv4 address. If needed, override `JVB_ADVERTISE_IPS` in the app's environment settings with the reachable LAN IPv4 address. Remove the override to restore detection.
- **Remote participants** — A local `.local` link is for the LAN. For remote calls, use a VPN that routes media and resolves your server name, or provide a public HTTPS origin with a trusted certificate. For a public installation, proxy HTTPS and WebSocket upgrades to the app through Umbrel, set `PUBLIC_URL` to an origin such as `https://meet.example.org`, and forward UDP 18946 to the same port on Umbrel. Set `JVB_ADVERTISE_IPS` to both LAN and public IPv4 addresses, for example `192.168.1.25,203.0.113.8`. Replace the example addresses. Open Jitsi on the public domain before copying the link. An HTTP tunnel alone does not carry the UDP stream. Carrier-grade NAT may prevent direct inbound connections.
- **After saving settings** — Wait for the services to restart and try a fresh room. Test from another network before sending out remote invitations.

## Storage and services

Back up `data/prosody` with the app. It contains hashed accounts and service state. The first start creates the host only if it is missing. Existing credentials survive restarts. The bridge and conference controller get separate secrets derived by Umbrel. The guest account domain is separate from the host domain.

The four upstream containers run as their unprivileged user with read-only root filesystems. Only the app proxy joins Umbrel's shared network. The bridge has a separate network for media. No XMPP or administration port is published. External STUN discovery, direct peer-to-peer calls and Jitsi's third-party requests are disabled. The package does not include server-side recording, streaming, transcription or dial-in services.

[Upstream project](https://github.com/jitsi/jitsi-meet) · [Docker release stable-11509-2](https://github.com/jitsi/docker-jitsi-meet/releases/tag/stable-11509-2) · [Jitsi deployment guide](https://jitsi.github.io/handbook/docs/devops-guide/devops-guide-docker/) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
