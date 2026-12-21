# TapMap for Umbrel

[TapMap](https://olalie.github.io/tapmap/) plots the approximate locations of network connections on your Umbrel. Open the app from the Umbrel dashboard and keep **Require Umbrel login** enabled. On a device named Umbrel the usual address is [https://umbrel.local:28387](https://umbrel.local:28387/). TapMap has no second login.

## First use

On first launch, allow time for the free DB-IP Lite City and ASN databases to download. No account is required. If the download fails, open **Tools → GeoIP Database Management** with **G**, check your internet connection and choose **Retry installation**. Use this same screen to update the databases.

| What you want to see | Where to look |
| --- | --- |
| Where a connection goes | Hover over a map marker or select a country in Insights. |
| First appearances of countries, providers and remote ports | Press **S** for Significant connections. |
| How activity changes over 30 days | Press **D** for the daily report and scroll to Providers or Countries. |
| Local TCP listeners and bound UDP ports | Press **O** and tick **Show system processes**. Host sockets appear as **System**. |
| LAN and loopback connections | Press **L**. |

Close the browser tab to keep collecting history. Use Umbrel to stop or restart the app. If you quit from inside TapMap, start it again from Umbrel.

## Scope and privacy

TapMap reads socket metadata from the host network namespace. It can see connections from umbrelOS and apps that share that namespace. Other devices on the LAN and connections inside separate Docker networks are outside its view. Locations are estimates. An open port alone does not establish that a service is reachable from the internet.

The monitor uses host networking with a private PID namespace. It cannot identify other host processes. It needs no Docker socket, host process mount or extra capabilities. Its HTTP server uses a Unix socket in the app’s run directory. Only the internal nginx service forwards requests from the Umbrel proxy. Both containers run as UID 1000 with read-only root filesystems. Neither publishes a port. TapMap’s usual TCP listener on 8050 stays disabled.

Destination lookups use local databases. With automatic location enabled, TapMap asks a public IP service for your address. The browser requests world map boundaries from Plotly. TapMap stores network history, preferences, GeoIP data and logs under `data/tapmap`. Protect backups and keep the interface private.

## Umbrel app settings

| Setting | Default | Effect |
| --- | --- | --- |
| `TZ` | `Etc/UTC` | Sets local report days and log times. For example, use `Europe/Berlin`. |
| `TAPMAP_CACHE_RETENTION_MIN` | `0` | Keeps inactive services on the map until restart or cache clearing. Enter a positive number of minutes to expire them sooner. History is independent. |
| `TAPMAP_LAT` and `TAPMAP_LON` | Automatic | Supply both coordinates to skip public IP lookup. A nearby city is sufficient. Leave both blank for automatic location. |

## Project

[TapMap 1.16.1](https://github.com/olalie/tapmap/releases/tag/v1.16.1) by Ola Lie uses the [MIT license](LICENSE.tapmap). This package uses the [upstream Docker image](https://hub.docker.com/r/olalie/tapmap) for AMD64 and ARM64. The gallery shows the original interface with sample activity and uses the [TapMap artwork](https://github.com/olalie/tapmap/blob/v1.16.1/docs/images/tapmap-logo.svg).

[Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream documentation](https://olalie.github.io/tapmap/docker/) · [Upstream issues](https://github.com/olalie/tapmap/issues)
