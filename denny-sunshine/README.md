# Sunshine on Umbrel

[Sunshine](https://github.com/SunshineStream/Sunshine) streams an app or a Linux desktop to [Moonlight](https://moonlight-stream.org/). Your Umbrel hosts the session. It runs without a monitor, HDMI adapter or dedicated GPU.

## Connect a device

1. Install **Sunshine** from Denny’s Umbrel App Store on an AMD64 or ARM64 Umbrel running umbrelOS 2.x. The first install needs internet access and several minutes to build the desktop from the official Sunshine image and Ubuntu 24.04 packages.
2. Open the dashboard tile over [Umbrel HTTPS](https://umbrel.com/support/basics/accessing-your-umbrel-over-https), normally [umbrel.local:27990](https://umbrel.local:27990). Keep **Require Umbrel login** on. At the second login prompt, use **sunshine** and the password shown under **Default credentials** in Umbrel. Use **Change Password** in Sunshine to replace this password.
3. On a device on your home network, open Moonlight. Add a PC manually using your Umbrel’s **local IPv4 address and port 27989**, for example `192.168.1.40:27989`. Use a Moonlight client that accepts custom ports. Umbrel reserves the default range for virtual machines. Choose **Sunshine on Umbrel** to request a PIN.
4. In Sunshine, open **PIN**, check the device requesting access, enter the four digits shown in Moonlight, give the device a name and click **Send**. Approve only requests you started yourself.
5. Start with **720p, 30 fps, H.264 and stereo**. Choose **Desktop** or a game in Moonlight. Use Moonlight’s **Quit App** action to close a running session before launching another app. Disconnecting alone can leave a session running.

## What you can stream

| Tile | What opens |
| --- | --- |
| Desktop | An IceWM desktop with an application menu in the lower left. |
| OpenTTD | A transport simulation with the free OpenGFX graphics and OpenSFX sound set. |
| Net | A puzzle from Simon Tatham’s collection. Rotate tiles until every computer connects to the server. |
| Files | PCManFM in the desktop’s home directory. |
| Terminal | A shell inside the container, running as the desktop user. |

In **Applications**, add a shortcut to an executable inside the container. For example, set the name to **Solo** and the command to `/usr/games/sgt-solo` to play Sudoku. Executables in `~/.local/bin` are also on the search path. The path has to exist inside the container. Only run software you trust.

This desktop is separate from the Umbrel dashboard and other apps. It cannot capture another computer’s screen or launch games from its library. To stream a game installed on a gaming PC, install Sunshine on that PC. Steam, Windows compatibility tools, GPU acceleration and emulated gamepads are outside this package. The container uses X11 for keyboard and mouse input, PulseAudio for sound and CPU encoding for video. Moonlight clients that support mouse emulation can translate touch or controller input into mouse movement.

## Network and access

| Host port | Use |
| --- | --- |
| 27990 TCP | Umbrel HTTPS and login, then Sunshine’s own web authentication |
| 27989 and 27984 TCP | Moonlight host information and pairing |
| 28010 TCP | Stream setup |
| 27998, 27999 and 28000 UDP | Video, control and audio |

Moonlight connects directly to the streaming ports. These ports are published on the host’s network interfaces and use Sunshine pairing independently of the Umbrel login. Use a trusted LAN, keep UPnP off and do not forward these ports on your router. A device with access to the management interface can configure commands. All paired clients share one desktop, including its files, terminal and saved sessions. Remove lost devices in Sunshine. To stop access immediately, stop the app in Umbrel.

## Storage and troubleshooting

- The app saves the desktop home under `data/home`. This includes the files in `.config/sunshine`, the pairing keys, custom shortcuts and local game data. Stop the app before a manual backup and keep that backup private. Restore the entire home directory together.
- To change the desktop size, use the app setting **DESKTOP_SIZE** in Umbrel. Match Moonlight to the selected resolution. If video stutters, return to 1280 × 720, lower the frame rate and try a wired connection. Performance depends on CPU load and the network.
- If discovery is empty, add the host by IPv4 with `:27989`. Discovery via multicast is unavailable on the isolated Docker bridge. Check that the client can reach the listed TCP and UDP ports. A working browser login alone does not test the streaming connection.
- Leave the configured port family, X11 capture, software encoder and local-only management access in place. The proxy uses loopback for the last HTTPS hop. Sunshine may report failed capability or discovery probes on startup. The expected encoder line is `Found H.264 encoder: libx264 [software]`.
- Umbrel builds this image locally using [the upstream Docker base](https://github.com/SunshineStream/Sunshine/blob/v2026.914.233613/DOCKER_README.md) pinned by digest. The desktop runs as UID 1000 with a read-only system, no Linux capabilities and no host input devices or Docker socket. Only the app proxy joins Umbrel’s shared network.

[Sunshine documentation](https://docs.lizardbyte.dev/projects/sunshine/v2026.914.233613/) · [Moonlight clients](https://moonlight-stream.org/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
