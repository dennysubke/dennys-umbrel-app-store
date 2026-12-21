# MinusPod for Umbrel

MinusPod turns a podcast subscription into a private RSS feed. Review a proposed cut in the waveform editor, keep an ad you want to hear or make it a skippable chapter. You can also import MP3 files and create feeds from YouTube channels or playlists.

## First launch

1. Open MinusPod from Umbrel over HTTPS. On a stock hostname the address is `https://umbrel.local:28388/ui/`. Trust the local certificate from your Umbrel on each listening device.
2. Copy the password under **Default credentials** in Umbrel into **Setup token**. Set a new MinusPod password of at least 12 characters. Choose **Continue** when the Docker instructions appear. Umbrel supplies the token, so you can leave the Compose file alone. Once the password is set, the token cannot sign you in or change the password.
3. Choose **Local network only**. Check **Feed address** and click **Save and continue**. Use the HTTPS origin with the port, for example `https://umbrel.local:28388`, without `/ui/`. Keep a separate copy of the encryption key before you finish the wizard.
4. Choose whether to use the optional AdSieve community features. Select **Neither** to keep your patterns local. Use **Add feed** to subscribe, then **Copy URL** to add the edited feed to a player that fetches subscriptions on your device.

## Listening and privacy

- Keep **Authenticated feeds** enabled. A feed URL includes a secret. Use a revocable subscriber key for each player or person. A global key also works across other feeds. A valid link can start processing, which may incur provider costs.
- The Umbrel proxy provides HTTPS. MinusPod handles the login and checks the keys on RSS and audio requests. Enabling an extra Umbrel login blocks most podcast clients. Use this setup on a trusted network and keep the management interface private.
- A player must resolve the Umbrel hostname and trust its certificate. Some apps ignore user-installed certificates or retrieve feeds on their own servers. Those apps cannot reach a local-only feed. The separate Culvert relay is optional and forwards feeds and audio through a third party when enabled.
- Use media you have permission to edit. YouTube downloads are subject to the source platform’s terms. SponsorBlock data is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Processing and storage

Plan for at least 2 CPU cores and 8 GB RAM. Longer shows and local language models need more memory. Whisper starts with the multilingual tiny model, automatic language detection and two CPU threads. The first transcription downloads model files. Adjust these settings in MinusPod.

The initial **LLM provider** is **None**. Mark ads manually to teach MinusPod recurring patterns. For YouTube, community SponsorBlock marks can identify segments. For automatic detection in new podcasts, open **Settings → AI and transcription → LLM provider** and connect Ollama or a supported service. For Ollama on the same Umbrel, use its reachable LAN address, for example `http://192.168.1.50:11434`, and select an installed model. With a remote provider, transcripts or audio may leave your network and usage charges may apply.

The app runs as UID 1000 on its own Docker network. Its only persistent mount, `data/minuspod`, contains the SQLite database, encryption key, media, model cache and local backups. Umbrel backups skip the disposable `.cache` directory. Protect the rest of the folder as sensitive data and stop MinusPod before restoring it. Keep the saved encryption key for encrypted database restores.

## Sources

[MinusPod 2.105.3](https://github.com/ttlequals0/MinusPod/releases/tag/v2.105.3) by Hemant Kumar and contributors is distributed under the [MIT license](LICENSE.minuspod). This is the upstream CPU channel, marked as a pre-release on GitHub. The package pins the [Docker image](https://hub.docker.com/r/ttlequals0/minuspod/tags?name=2.105.3-cpu) by its AMD64 and ARM64 index digest.

[Documentation](https://minuspod.app/docs/) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-minuspod)

The gallery uses the upstream [waveform icon](https://github.com/ttlequals0/MinusPod/tree/v2.105.3/frontend/public) and [screenshots](https://github.com/ttlequals0/MinusPod/tree/v2.105.3/docs/screenshots) of the feed library, ad editor and episode player.
