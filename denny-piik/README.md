# Piik on Umbrel

[Piik Server](https://piik.tv/) hosts rooms for voice chat, screen sharing and synchronized video playback. This package runs the upstream 3.1.0 image for Linux AMD64 and ARM64. It stores the channel, room settings and chat history on your Umbrel.

## Start a room

1. Set up trust for your Umbrel’s local HTTPS certificate on each device. Open Piik from the dashboard using the local hostname, usually `https://umbrel.local:18480`. Use the same hostname on later visits so the browser can find your identity.
2. Choose a nickname and select **Create your first room**. To give a new room a specific name, use the plus button beside **Rooms**.
3. Choose **Invite**. Share the invitation link privately or ask a friend to open the same Piik server, select **Join a room** and enter the six-digit code. If you set a password, guests joining by code need it too.
4. Choose **Join voice** to talk or **Start sharing** to show a browser tab, window or camera. Grant the relevant permissions when prompted. Native screen control and co-play require the compatible [Piik App](https://github.com/TNTcraftHIM/Piik/releases).

## Access and administration

Use a trusted LAN. Guests need no Umbrel account. Anyone who can reach the channel can create a room and consume storage. A new channel starts empty. Members create unlisted, invitation-only rooms. Other users may still see channel membership. Protect invitation links like passwords. Resetting a link does not remove existing members.

Room creators manage their own rooms. For channel administration, open the **Umbrel host terminal** and run the following command.

```sh
sudo docker exec denny-piik_web_1 /app/piik-server owner-link
```

Open the printed link in your own browser within 60 seconds. It works once. Keep it private. The browser remembers the owner identity. Run the command again if you change browser profiles or clear site data. The owner seed initializes the channel only once.

## Network settings

Umbrel serves HTTPS and WebSockets on TCP 18480 and routes them to Piik on its private network. Piik listens separately on UDP 18480. Allow it between devices. The app advertises the host’s LAN IPv4 address. If you change networks, restart Piik to refresh it.

The default ICE list is empty for LAN use. Screen, voice and file transfers prefer direct connections. With forwarding set to `auto`, Piik can relay traffic through your Umbrel. If chat works but media fails, check UDP reachability, Wi-Fi client isolation and **Room settings → Network**.

For a second, controlled network, use the advanced app settings. Set `PIIK_INVITATION_ORIGIN` to an HTTPS origin that proxies the same site and WebSockets. The original local HTTPS address stays valid. For server forwarding across networks, configure a reachable `PIIK_UDP_PUBLIC_ADDRESS` and forward its UDP traffic to port 18480. A web tunnel alone does not carry UDP. Use `PIIK_ICE_SERVERS` for custom STUN or TURN servers. Keep access restricted to trusted participants.

## Backup

Back up the app through Umbrel. For a manual copy, stop Piik and preserve the complete `data/channel` directory, including its keys and databases. Use storage with Unix permissions and local socket support. Keep enough free space for backup and import staging under `data/tmp`. Browser identities should be kept separately.

[Piik user guide](https://github.com/TNTcraftHIM/Piik/blob/v3.1.0/docs/guide/README.md) · [Server settings](https://github.com/TNTcraftHIM/Piik/blob/v3.1.0/crates/server/README.md) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
