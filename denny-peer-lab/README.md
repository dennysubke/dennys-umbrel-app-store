# Peer Lab on Umbrel

[Peer Lab 1.5.0](https://github.com/benunskilled/peer-lab/releases/tag/v1.5.0) by benunskilled maps the peers connected to your Bitcoin node. It estimates who delivered each new block first using Bitcoin Core’s per-peer timestamps. A tie gives no peer credit. Treat software and behaviour labels as clues, especially before disconnecting a peer.

## Getting started

1. Install the official **Bitcoin Node** app and let it sync. Umbrel supplies the RPC credentials, chain and ZMQ block notifications.
2. Install **Peer Lab** and open it from Umbrel on port **8797**. Sign in through Umbrel. The dashboard has no separate password.
3. On first launch the sections are collapsed. Open **Map** to select a region, or expand **Inbound**, **Outbound** or **Manual** to inspect individual peers. Tor, I2P and CJDNS peers appear outside the map. Block history begins with the next new block. Older blocks are not imported.
4. Add the **Traffic** widget to the Umbrel home screen for today's sent and received bytes and inbound and outbound peer counts.

The original Peer Lab store package also uses port 8797. Run one copy at a time. Back up an existing installation before removing it. This package has its own data directory and does not import history from another store, Bitcoin Lab or Peer Map.

## Controls and privacy

- **Slot Fill** starts off. It can use up to eight manual slots to connect to peers in additional regions or networks. Manual actions and Slot Fill can change live connections and the node’s `addnode` list.
- **Stratum Race** starts off. When enabled it contacts mining pools directly and reveals your public IP address to them even when Core uses Tor. It measures job timing without submitting shares.
- Location and operator lookups use bundled databases. Peer Lab does not mount Bitcoin's data directory, modify `bitcoin.conf` or need a wallet. Keep the dashboard behind Umbrel authentication. Software running on the host network can also reach the internal dashboard. See [upstream security notes](https://github.com/benunskilled/peer-lab/blob/v1.5.0/SECURITY.md).

## Data and maintenance

The dashboard, peer profiler, relay profiler, Stratum worker and map service use one digest-pinned upstream image for AMD64 and ARM64. The internal API token is derived for this installation. No service publishes a separate host port.

Use Umbrel backups or stop Peer Lab before copying the whole `data/` directory. SQLite history, settings and network-specific databases live under `data/sqlite/`. Protect backups as they can contain peer addresses. If the map or block count stays empty, check Bitcoin Node sync and peer connectivity first.

[Upstream source and MIT license](https://github.com/benunskilled/peer-lab/tree/v1.5.0) · [DB-IP Lite](https://db-ip.com) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) · [Natural Earth](https://www.naturalearthdata.com/) · [Data credits](https://github.com/benunskilled/peer-lab#data-and-licence)
