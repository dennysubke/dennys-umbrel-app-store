# Temps on Umbrel

[Temps](https://temps.sh/) deploys web services and keeps their builds, logs, traffic and errors together. This package runs [0.1.0-beta.68](https://github.com/gotempsh/temps/releases/tag/v0.1.0-beta.68) on AMD64 and ARM64. It targets a trusted private network with an RFC 1918 IPv4 address.

## Deploy a first site

1. Open Temps from the Umbrel dashboard. On a default installation use [https://umbrel.local:18948](https://umbrel.local:18948). Trust your Umbrel local certificate authority if prompted. The first start initializes TimescaleDB and can take several minutes.
2. Sign in with `admin@temps.local` and the initial password shown in Umbrel. This is a local account. Set your own password and a working email address before relying on password recovery. Umbrel continues to show the original password.
3. Create a service from a Docker image. For a first test use `nginx/nginx-unprivileged:1.30.9-alpine` with container port `8080`. Temps runs workloads without root privileges by default, so choose an image that supports this. Deploy it and watch the deployment log until the service is running.
4. Copy the hostname of the production environment or add your own project domain. Point it at the private IPv4 address of your Umbrel in your LAN DNS. Keep the hostname in the browser so Temps can select the right service. For example, if you assigned `demo.home.arpa`, open `http://demo.home.arpa:18949/`.

To test before changing local DNS, replace the example address and hostname with the ones from your installation.

```sh
curl --resolve demo.home.arpa:18949:192.168.1.20 http://demo.home.arpa:18949/
```

## Access and isolation

| TCP port | Purpose | Access |
| --- | --- | --- |
| 18948 | Management console | Umbrel HTTPS and login, then Temps sign-in |
| 18949 | Project HTTP | Private IPv4 interface, direct to the project router |
| 18950 | Project HTTPS | Same interface, requires a certificate for the project hostname |

The bundled server has no Chromium browser, so automatic website preview screenshots are disabled. This does not affect the deployed sites.

The project ports do not require Umbrel login. Use each deployed app's own authentication and TLS for sensitive data. The Umbrel certificate covers the dashboard, not arbitrary project domains. DNS, certificate issuance and public ingress are not configured automatically. Links assuming standard ports need the explicit project port or a reverse proxy that preserves the project hostname. Keep the management console private. External Git webhooks and other callbacks need their own reachable endpoint.

Temps shares the network namespace of a dedicated Docker engine so it can reach the loopback ports of its own workloads. The console accepts requests from the outer bridge gateway used by umbreld. The database, the management listener and the engine API have no host port mappings. Only an internal Unix socket connects Temps to the engine. The socket volume contains no application state.

**The Docker helper runs privileged.** It does not mount Umbrel's Docker socket, but a compromised helper can still affect the entire device. Only run trusted repositories, images and build scripts. Keep the app behind Umbrel authentication and avoid untrusted tenants. This package does not provide hardware virtualization or a dedicated public server.

## Storage and updates

- `data/temps` holds the server configuration, installation secrets, working files and logs.
- `data/postgres` holds PostgreSQL 18 with TimescaleDB, including project metadata and analytics. This installation uses the built-in PostgreSQL backend without an additional ClickHouse instance.
- `data/docker` holds the nested engine's images, volumes and containers. Builds and retained images can consume substantial disk space.

Back up your project databases and volumes before uninstalling. Stop Temps before taking a filesystem copy of the complete data directory. Keep the installation secrets and Umbrel recovery material private. Restoring only the database can leave stored credentials unreadable. Use Umbrel for updates. Server usage telemetry and the console self-updater are disabled.

[Deployment guide](https://temps.sh/docs/your-first-deployment) · [Domains and TLS](https://temps.sh/docs/domains-ssl) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
