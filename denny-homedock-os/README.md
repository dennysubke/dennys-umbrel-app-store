# HomeDock OS on Umbrel

[A browser desktop for your files and self-hosted apps](https://github.com/BansheeTech/HomeDockOS)

Use File Explorer, Writer, Sheets and PDF Editor on a private desktop. HomeDock OS runs alongside umbrelOS and has a separate catalog, account and storage. Installing it leaves the Umbrel operating system and your existing app containers in place.

## First launch

1. Install **HomeDock OS** from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Use a trusted network with a private IPv4 address and local Linux storage that supports Linux permissions and Docker storage.
2. Trust the HTTPS certificate in Umbrel settings on each client. Open HomeDock OS from Umbrel and sign in to Umbrel if prompted. The default address is [https://umbrel.local:8987](https://umbrel.local:8987). Use your own device name if it differs.
3. Create a HomeDock account within 15 minutes of startup. Choose a unique password of up to 30 characters. If the time expires, stop and start HomeDock OS in Umbrel. This reopens setup only until you have created the account.
4. Sign in with your new HomeDock credentials. Keep HTTPS termination in Umbrel. Leave native certificates and dynamic DNS off. The gateway expects HTTP on port 8080 inside the web container.

## Installing apps inside HomeDock

Choose a trusted app in HomeDock’s App Store and edit its port mapping before installation. The left side is the host port. Use a different free port from **18970 through 18979** for each TCP endpoint you want to open on the LAN.

For example, if IT-Tools proposes `2195:80`, change it to `18970:80`. Once it is running, visit `http://<Umbrel LAN IPv4>:18970` using your Umbrel’s private IP address. Use HTTPS if that application serves HTTPS itself. The HomeDock launcher can also open a mapped port using your Umbrel hostname.

| Interface | Reachability |
| --- | --- |
| Desktop on TCP 8987 | Umbrel HTTPS and login, followed by HomeDock login |
| TCP 18970–18979 | Directly on the private IPv4 interface. Each app must provide its own authentication. |
| Other ports and UDP | No LAN forwarding through this package |
| Docker API | Private Unix socket shared by the desktop and its own engine |

**Never forward these ports to the internet.** A child app can be reachable by other devices on your LAN immediately after installation. Keep databases on their internal networks. Apps that require host networking, hardware devices, privileged access to Umbrel, fixed public ports, multicast or wildcard subdomains may be unsuitable. Check image support for your CPU when installing additional apps.

## Access and storage

- The web service runs as UID 1000 with a read-only root filesystem and all Linux capabilities dropped. Its dedicated Docker daemon runs as root in a privileged container. This reduces interference with Umbrel’s containers but does not provide a security sandbox. Treat the desktop as an administrative tool. Review third-party Compose files before installing them. There is no mount of Umbrel’s Docker socket, host root or shared user folders.
- The upstream image normally discovers the host path by inspecting its own container. Here both services see the same `/DATA` mount. The startup script selects the dedicated engine and launches the original HomeDock server. It retains the upstream setup wizard, disables HomeDock’s mDNS advertisement and switches off usage reporting by default. Upstream IP discovery, notifications, update checks, catalogs and image downloads can still contact external services.
- The app data directory holds settings and Drop Zone keys in `config`, documents and desktop state in `packages`, app definitions in `compose`, bind mounts in `DATA`, and the engine’s images and named volumes in `docker`. It also includes logs and the legacy Drop Zone directory. Use HomeDock’s default app paths or a named volume for persistent data. Paths outside these mounts can disappear on a restart.
- For a consistent backup, stop HomeDock OS in Umbrel first. Back up the entire data directory, including numeric ownership and the keys, and export important files separately. Removing the package removes the desktop and its managed apps. An engine image backup may depend on the host filesystem and architecture.

## Software and support

The package pulls unmodified, digest-pinned images for AMD64 and ARM64 from [Banshee Technologies](https://hub.docker.com/r/bansheetech/homedock-os) and [Docker](https://hub.docker.com/_/docker). The upstream [PolyForm Strict 1.0.0 license](https://github.com/BansheeTech/HomeDockOS/blob/main/LICENSE.md) covers noncommercial use. The store provides integration files only.

[HomeDock documentation](https://docs.homedock.cloud/) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-homedock-os) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
