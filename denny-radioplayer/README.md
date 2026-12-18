# RadioPlayer on Umbrel

[RadioPlayer](https://github.com/jailsonsb2/RadioPlayer/tree/d23db7ca593f82d05706d99ef448a4e366f81ddc) plays one live radio station in the listener’s browser. The browser handles the audio, so you can listen on your phone or computer without connecting speakers to Umbrel.

## Tune in

1. Open RadioPlayer in Umbrel, usually at [https://umbrel.local:18497](https://umbrel.local:18497). Trust Umbrel’s local HTTPS certificate and sign in. The controls follow your browser language in German, English or Brazilian Portuguese.
2. Press **Play** if the browser blocks autoplay. The default station is **Jailson Web Rádio**, the upstream demo. On desktop, select the speaker to change the volume. On a phone, use the device volume controls.
3. When lyrics are available, select the music note. A video button appears if the tracker supplies a YouTube clip. Select a recent track with a play badge to watch its video. Video playback pauses the radio.
4. Use **Space** or **P** to play or pause, **M** to mute, the arrow keys up and down for volume, or **0–9** for volume in steps of ten percent.

## Change the station

Open RadioPlayer’s app settings in Umbrel. Set **RADIO_NAME** and **URL_STREAMING**, save, wait for the app to restart and reload the player. The station applies to all listeners. Test the direct HTTPS audio link in your browser first. A station homepage or a playlist file may open in a browser without providing a playable audio stream. Use a supported format such as MP3.

If you also run [AzuraCast](../denny-azuracast/) in this store, try the direct HTTPS mount for your station. For example, a station named northwave might use https://umbrel.local:18495/listen/northwave/radio.mp3 while you are signed in to Umbrel. Substitute your own host, station and mount. Keep **METADATA_MODE** on **auto** or **off** for a local station.

| METADATA_MODE | What the listener’s browser requests |
| --- | --- |
| auto (default) | The demo reads title changes directly from Zeno and builds a history in the open tab. Other URLs play audio only. |
| public | The full stream URL goes to api.twj.es for current and recent tracks, album art and optional YouTube video IDs. Use only with a public stream. |
| off | Only the configured audio stream and its redirects. No song lookups. |

The browser contacts the station directly, including when it attempts autoplay. It can reveal the listener’s IP address to the station and any services it uses. All signed-in listeners can read the URL. Keep the Umbrel login enabled and never put credentials, private tokens or expiring signed links in the settings.

With online song information, artist and track names can be sent to Apple’s iTunes service for covers and to lyrics.ovh or LRCLIB for lyrics. In public mode twj.es can also look up covers. Artwork loads from the returned image hosts. Video mode embeds YouTube through youtube-nocookie.com. Browser storage remembers volume and video mode. Turning video mode off stops automatic video selection.

## Troubleshooting

- **No audio** — press play, check device volume and try the station link directly on the same device. Use HTTPS and check the certificate, codec and station availability.
- **No title or cover** — the station or its lookup service may lack metadata. Public mode depends on an external tracker which can be offline. Audio works independently. The demo history fills as songs change, up to four previous tracks.
- **Old station** — reload all open tabs after saving the app settings. Umbrel retains the settings across restarts. Clearing site data resets the browser’s local preferences.

## Packaging and source

The package bundles upstream commit d23db7c with a [reviewable patch, local assets and build instructions](../.github/tests/radioplayer/). The upstream Docker build for this revision failed. The published image pointed to an earlier revision. This package serves the source directly using a pinned multi-architecture nginx image. No build, download of application files or separate account is needed at startup.

The container runs as UID/GID 101, drops all capabilities, uses an internal network and writes only to a temporary filesystem. Umbrel handles HTTPS and authentication. The player has no database, audio archive, host port bindings or shared folder access. The bundled client omits the upstream offline cache and station-specific promotion. Fonts load locally. A source link in the player downloads the exact static client without the station settings.

RadioPlayer © 2024–2026 Jailson Bezerra, distributed under the [GNU AGPL v3](LICENSE). The Umbrel adaptations of 18 December 2026 use the same license. The bundle includes the Poppins and Font Awesome font licenses and the MIT notices for Font Awesome CSS and Animate.css.

To rebuild from the store root on Linux with Bash, Node.js, Git, curl and GNU tar, run the following command. Omit the final argument to regenerate the archive and checksum.

~~~sh
bash .github/tests/radioplayer/build.sh --check
~~~
