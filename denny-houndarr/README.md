# Houndarr on Umbrel

A search scheduler for missing items and quality upgrades in your media library

## First login

1. Keep **Require Umbrel login** enabled. Trust the local certificate, open [Houndarr](https://umbrel.local:6977/) and adjust the hostname if needed. Use HTTPS for secure cookies.
2. Create the local administrator on the setup screen and sign in. There is no default password. Use a unique password and keep it separate from your Umbrel credentials.
3. In **Settings**, select **Add Instance**. Choose a supported manager, enter its reachable service URL and API key, then test the connection before saving. Use a service you control, not a public endpoint.

## Search limits

Start with a small batch, a long cooldown and a low hourly cap. Review the dashboard and logs before enabling upgrades. Your existing media manager handles results and any downloads. Respect indexer limits and only search for material you have the right to obtain.

## Storage and troubleshooting

Stop Houndarr and back up `data/config` as a unit. It contains sensitive account, database and key material. Restrict backup access. No media folder or Docker socket is required. Inside the container, localhost means Houndarr itself. A browser login page returned by another app is not its API. Keep login protections enabled and use a supported, authenticated service endpoint reachable from the container.

See the [guide](https://av1155.github.io/houndarr/) and [source](https://github.com/av1155/houndarr/tree/v1.15.0).
