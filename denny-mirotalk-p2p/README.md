# MiroTalk P2P on Umbrel

A browser-based meeting room for peer-to-peer video calls

## Start a meeting

1. Install MiroTalk P2P. On each device, trust the local HTTPS certificate from your Umbrel's settings, then open the app from the dashboard.
2. Sign in as `host` with the app password shown by Umbrel. Choose a room name or use the random-name button, then enter the meeting and allow camera and microphone access.
3. Use **Invite** or **Share room** inside MiroTalk to copy the guest link. It ends in `/join/<room-name>`. Keep the host's address-bar URL private because it can contain a sign-in token. Guests open the invite link and choose a display name. Guests who arrive early can wait for the host to open the room.

The host can lock a meeting or admit guests individually. To enable the lobby for every new room, turn on `LOBBY_ENABLED` in the advanced app settings. Rooms and their live contents exist while the server is running. Save any recordings, chat or whiteboards you want to keep on your device before leaving.

## Invite people outside your home

Open the app through a public HTTPS address reachable by all guests and share the invite generated there. Configure your reverse proxy to forward the entire site, including WebSocket upgrades, to the app's Umbrel port `4589`. Have the public proxy set forwarding headers from the incoming connection. With umbrelOS LAN HTTPS as the upstream, use the device's certificate hostname and trust its local certificate authority. People on a shared VPN can also use an HTTPS address they can all reach.

STUN helps browsers establish direct media connections. By default they use Google's `stun:stun.l.google.com:19302`. You can replace it or turn it off for LAN-only use. MiroTalk also loads browser libraries from public CDNs.

If guests can enter the room but cannot hear or see each other, enter your TURN provider's URL, username and credential in the app settings. Choose a relay reachable by all participants, such as TURN over TLS on TCP 443 for networks that block UDP. A web tunnel carries meeting invitations and signaling. Audio and video travel over WebRTC, directly between browsers or via the configured relay. [Self-host a TURN relay](https://docs.mirotalk.com/coturn/stun-turn/)
