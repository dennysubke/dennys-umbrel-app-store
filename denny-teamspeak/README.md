# TeamSpeak 3 Server on Umbrel

A private voice chat server for friends and gaming groups

## Start your first conversation

1. Install **TeamSpeak 3 Server** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open the dashboard tile over HTTPS on port **8949**.
2. Review the [TeamSpeak terms](https://www.teamspeak.com/en/terms-and-conditions/) and the LICENSE file in the linked server archive. If you agree, check the box and choose **Accept and continue**. The server process waits for this decision on every new installation.
3. Name your server and choose a password. Save it before clicking **Create server**. The app creates one password-protected virtual server with 32 slots and keeps it off the public server list. See [TeamSpeak’s licensing information](https://support.teamspeak.com/hc/en-us/articles/360002712958-How-do-I-set-up-my-own-non-commercial-TS3-server) for the conditions of free non-commercial use.
4. Install a compatible [TeamSpeak client](https://www.teamspeak.com/en/downloads/). Connect using the address under **Access** and your server password. For example, enter `umbrel.local:9990` or use the LAN IP of your Umbrel with port 9990 if your device cannot resolve local names.
5. Under **Access**, select **Show privilege key** and copy it. In the connected TeamSpeak 3 client, choose **Permissions → Use Privilege Key** and redeem it once. Keep the key and your client identity private. Back up your identity in the client.

The Umbrel dashboard lets you see connected users, create permanent channels with optional passwords and change the server password. Use the TeamSpeak client for voice, files and detailed permissions. The dashboard can show an unused key for the standard Server Admin group. It hides the key after 30 seconds and never creates another one automatically.

## Network access

| Function | Port | Access |
| --- | --- | --- |
| Management dashboard | 8949 TCP | HTTPS through Umbrel login |
| Voice | 9990 UDP | Direct from the TeamSpeak client |
| File transfers | 30034 TCP | Direct from the TeamSpeak client |
| ServerQuery | 10011 TCP | Loopback inside the app only |

Share the server address and voice password with people you trust. Keep your Umbrel login and privilege key to yourself. For remote use, prefer a VPN that carries UDP. If you choose port forwarding, use the same voice and file ports externally and give clients a reachable IP address or DNS name. Keep the dashboard and ServerQuery private. A browser tunnel alone cannot carry the UDP voice connection.

## Images and storage

| Platform | TeamSpeak 3.13.9 runtime |
| --- | --- |
| AMD64 | [Docker Official Image](https://hub.docker.com/_/teamspeak) |
| ARM64 | [Community image by ramius86](https://github.com/ramius86/ts3server-arm64) running the Linux x86-64 server through Box64 |

The ARM64 build uses emulation and may require more CPU. Both architectures use pinned image digests, the same storage layout and an unprivileged launcher. The launcher replaces the image entrypoint to enforce the license gate and run as UID 1000. No host emulation setup or Docker socket is required. The dashboard is a community addition to the [upstream server](https://github.com/TeamSpeak-Systems/teamspeak-linux-docker-images). The TeamSpeak mark comes from [TeamSpeak](https://www.teamspeak.com/user/themes/teamspeak/images/logo_front.svg).

Back up the complete app in Umbrel. For a manual backup, stop the app before copying both directories. Treat the backup as private.

| Directory | Contents |
| --- | --- |
| `data/server` | SQLite database, channels, groups, uploaded files, server identity and logs |
| `data/setup` | License acknowledgement for this server version |

The dashboard uses Umbrel’s installation seed for its own ServerQuery credential. Preserve the matching Umbrel recovery material. The voice password is separate. If you forget it, set a new one in **Access** and send it to your group.

[TeamSpeak support](https://support.teamspeak.com/) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
