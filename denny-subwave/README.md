# SUB/WAVE for Umbrel

Run a radio station from your own music library. Everyone listens to the same live broadcast. The DJ can take requests, introduce songs and switch voices and playlists as the schedule changes.

## First broadcast

1. Open SUB/WAVE from Umbrel and trust Umbrel’s local HTTPS certificate. The usual address is `https://umbrel.local:28385/`. Keep **Require Umbrel login** on. The first visit opens the setup wizard at `/onboarding`.
2. Sign in as **admin** with the password listed under **Default credentials** for SUB/WAVE in Umbrel. This is the station’s own admin login. Use it again at `/admin`.
3. Give the station a name. Choose **Demo library** to test the setup with generated tones, or connect Navidrome, Jellyfin or Plex for real music. For another source on this Umbrel, see the table below.
4. For the AI DJ, select an Ollama server with an installed text model or enter a supported provider’s API key. Hosted providers can receive track details and requests and may charge for use. No model server or subscription is bundled. Start with Piper for local speech.
5. Save the settings and open `/listen`. Use **Shows** to plan the week and **Personas** to set each host’s voice and style. Set **TZ** in Umbrel’s app settings to your time zone, such as `Europe/Berlin`. The schedule follows it when the station time zone is set to Auto.

## Connecting other apps

For the official apps on the same Umbrel, start the source first and save the matching setting in **SUB/WAVE → App settings** in Umbrel. Then enter the internal address in the station wizard. The music server still requires its own credentials. Use a dedicated account with access to the intended music library.

| App on this Umbrel | Umbrel setting | URL inside SUB/WAVE |
| --- | --- | --- |
| [Navidrome](https://github.com/getumbrel/umbrel-apps/tree/master/navidrome) | LOCAL_MUSIC = Navidrome | `http://local-services:4533` |
| [Jellyfin](https://github.com/getumbrel/umbrel-apps/tree/master/jellyfin) | LOCAL_MUSIC = Jellyfin | `http://local-services:8096` |
| [Ollama](https://github.com/getumbrel/umbrel-apps/tree/master/ollama) | LOCAL_OLLAMA = On | `http://local-services:11434` |

For Plex running in host mode, enter the server’s LAN address and Plex port, normally 32400. For external servers leave the local settings off and supply an address reachable from the containers. Prefer HTTPS. Inside a container, `localhost` points back to that container. Switching off a local connection does not remove any saved credentials from SUB/WAVE.

## Access and storage

- Umbrel protects the player, stream and admin console. Use a signed-in browser. A standalone radio or mobile client that cannot complete Umbrel’s login will not be able to tune in by URL alone. Keep the station private and never share your Umbrel or station admin password with listeners.
- The six upstream services run on a separate station network. Only Caddy faces the Umbrel app proxy. A stateless relay reuses the router image and listens on the station network only for selected local connections. It has no station files. No service publishes a host port or mounts the Docker socket.
- The controller and audio services share `data/state`. It includes station profiles, settings, credentials, the library index, generated audio and optional recordings. Only `data/state/router` is mounted into the music router. Stop the app before restoring the complete directory and treat backups as sensitive. Hourly recording and audio analysis can consume substantial disk space.
- The standard CPU analyzer uses one job per queue. The optional GPU and heavy speech images, Demucs, CLAP and Docker statistics are omitted. For a small host, run the language model on another machine.

## Sources

[SUB/WAVE 1.38.0](https://github.com/perminder-klair/subwave/releases/tag/v1.38.0) by Parminder Klair and contributors is distributed under the [MIT license](LICENSE.subwave). The six images are pinned to the upstream AMD64 and ARM64 indexes. The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-subwave) uses the original [disc mark](https://github.com/perminder-klair/subwave/tree/v1.38.0/web/lib) and [player, persona and schedule screenshots](https://github.com/perminder-klair/subwave/tree/v1.38.0/web/public/screenshots).

[Operator manual](https://www.getsubwave.com/manual) · [Report an Umbrel packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
