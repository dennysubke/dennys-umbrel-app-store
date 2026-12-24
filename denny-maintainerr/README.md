# Maintainerr on Umbrel

A cleanup tool for Plex, Jellyfin and Emby libraries

[Maintainerr](https://maintainerr.info/) finds titles that match your rules and groups them into collections. For example, you can review films that nobody has watched in 90 days before deciding what to keep.

## Connect your server

1. Trust the Umbrel HTTPS certificate on this device. Open [Maintainerr](https://umbrel.local:6246/) from Umbrel and keep **Require Umbrel login** enabled. Maintainerr has no login of its own. Anyone who can reach its API can change your settings and rules.
2. Select **Let's get started** and choose one existing media server. Use the actual hostname of your Umbrel in the examples below. For another device, use its LAN address or a trusted HTTPS endpoint. Inside the container, `localhost` points back to Maintainerr.
3. Test the connection and save it. If you also use Radarr or Sonarr, add each one under **Services** with its own API key. The media server works without either of them.

| Official app on this Umbrel | Local address | Setup |
| --- | --- | --- |
| Plex | `umbrel.local` on port `32400` | Sign in with Plex and select the server |
| Jellyfin | `http://umbrel.local:8096` | Create a key under **Dashboard → API Keys**, choose **Test Connection**, select the admin user and save |
| Emby | `http://umbrel.local:8103` | Enter the server URL and an Emby API key |
| Radarr | `http://umbrel.local:7878` | Get the API key from **Settings → General** |
| Sonarr | `http://umbrel.local:8989` | Get the API key from **Settings → General** |

Use HTTP only on a trusted local network. The package maps the local Umbrel hostname to Docker's host gateway. If you rename the device, restart Maintainerr and update saved URLs. If you see the Umbrel login page when testing a connection, check that the target app allows access to its API. Keep the login on Maintainerr itself enabled.

## Try a rule without deleting files

1. Choose **Rules → New Rule** and select a library. **Selecting or changing the library sets the action to Delete.** Switch it to **Do nothing** for your first run. Set your conditions and check the action again before saving. To keep the test collection off your media server, enable **Keep in Maintainerr only**. This option controls where the collection appears and does not prevent deletion.
2. Click **Run Rules**. Open the collection under **Collections** to inspect matches. Use **Test Media** to find out why a title matched and **Exclude** to protect favorites.
3. Back up your media before changing the action. **Take action after days** counts from the date a title joined the collection. Older entries could already qualify at the next collection run. Check the exclusions again before turning on deletion.

Maintainerr starts with no rules. The package mounts only its own data. Connected services can still remove files through their APIs. Direct cleanup of leftover folders requires filesystem access and is unavailable in this configuration.

## Storage and privacy

- Settings, API keys, rules, collections and artwork live in `data/config`, mounted at `/opt/data`. Stop the app before a manual backup and keep that directory private. Umbrel backups skip logs and the UI files rebuilt at startup. Back up the media library separately.
- The web service runs as UID and GID 1000 with a read-only root filesystem. Only the authenticated Umbrel proxy serves the UI and API. The weekly usage report is disabled. Optional integrations can send metadata to the services you configure.
- Set **TZ** in Umbrel app settings for schedules and logs. The default is `Etc/UTC`. For German local time, use `Europe/Berlin`.
- The pinned image supports AMD64 and ARM64. On older x86 processors without x86-64-v2, poster generation and overlays are unavailable.

[Quick start](https://docs.maintainerr.info/quick-start/) · [Release notes](https://github.com/Maintainerr/Maintainerr/releases/tag/v3.34.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
