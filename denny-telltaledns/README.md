# TelltaleDNS on Umbrel

A DNS filter that explains why a domain was blocked

## Try it on one device

1. Reserve a private IPv4 address for Umbrel in your router. Open TelltaleDNS from Umbrel and trust the local Umbrel certificate on your device if prompted. The dashboard uses HTTPS on port `8996`.
2. Sign in as `admin` with the password in **Default credentials**. You can change it in TelltaleDNS. Umbrel shows the original password even after you change it.
3. If port `53` was free at first start, set one device’s DNS server to your Umbrel’s LAN address. Open a website, then check **Query log**. Select **Why?** beside a query to trace its answer. If you see no queries, check whether a VPN or browser uses a separate DNS provider.
4. To extend filtering to your network, advertise the Umbrel address as the DNS server through DHCP. This lets the resolver distinguish devices. A router that forwards every request itself can appear as a single client. The installer leaves DHCP and router settings untouched.

Before stopping or removing TelltaleDNS, restore your previous DNS settings on clients and the router. Devices relying on the app may otherwise lose name resolution.

## When another DNS server is running

At first start the package checks TCP and UDP on the selected LAN IPv4 address. A loopback-only system resolver can stay in place. If another service such as Pi-hole or AdGuard Home occupies port `53` on that address, the package selects `5453` for both protocols. Docker rejects a conflicting bind if that port is also occupied. The choice is saved in `data/dns-port` and survives restarts.

With `5453`, use a DNS forwarder or a client that supports a custom port. An ordinary DNS field accepting only an IP address always uses port `53`. To check the active bindings on Umbrel, run `sudo docker port denny-telltaledns_server_1`. From another computer with dig, substitute your Umbrel address and the published port in these commands.

```sh
dig @192.168.1.20 -p 5453 example.org
dig +tcp @192.168.1.20 -p 5453 example.org
```

To switch ports later, stop TelltaleDNS and verify the desired LAN port is free for both TCP and UDP. Set the single line in the app’s `data/dns-port` file to `53` or `5453` and start it again. Keep both ports private. Never expose a DNS resolver to the internet.

## Filtering and privacy

The starter configuration uses the [HaGeZi Pro](https://github.com/hagezi/dns-blocklists) blocklist. For external names, TelltaleDNS asks Cloudflare and Quad9 in parallel using DNS over TLS. Both providers can receive the same query. Allow outgoing TCP port 853 and HTTPS for blocklist downloads. DNS between LAN clients and Umbrel is ordinary unencrypted DNS. This package publishes IPv4 DNS only.

TelltaleDNS stores users, local records, filtering rules, downloaded lists and query history under `data/state`. The query log contains domain names and device addresses. Change the seven-day retention period in Umbrel’s app settings. Stop the app before a manual backup and keep the whole data directory private. The container runs as UID 65532 with a read-only root filesystem and no Linux capabilities. Docker bridge networking preserves individual LAN client IPs on direct connections, but host MAC discovery is limited. Avoid binding listeners to the host’s network interfaces in the app.

[Release 0.11.0](https://github.com/paimonsoror/telltaledns/releases/tag/v0.11.0) · [Documentation](https://paimonsoror.github.io/telltaledns/) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-telltaledns)

The icon and interface captures come from [TelltaleDNS](https://github.com/paimonsoror/telltaledns/tree/v0.11.0/site/assets) and show the project’s demo network. Copyright © 2026 The TelltaleDNS Authors. See the [upstream MIT license](https://github.com/paimonsoror/telltaledns/blob/v0.11.0/LICENSE-MIT).
