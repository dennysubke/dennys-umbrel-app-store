# Local Translator

Local Translator is an independent community package built on [LibreTranslate software 1.11.0](https://github.com/LibreTranslate/LibreTranslate/tree/v1.11.0). It is not affiliated with or endorsed by the LibreTranslate project. The package provides its own web interface and icon and runs the unmodified upstream container in API mode.

## First start

Open **Local Translator** from your Umbrel home screen. Sign in to Umbrel if prompted. For clipboard access, use the HTTPS address and trust the certificate from your own Umbrel. There is no second login, cloud account or API key.

The first run downloads about 1.53 GB for the eight default languages. Allow at least 3 GB of free storage for this selection, the images and temporary files. Open the app to follow progress. An interrupted download retries automatically and keeps completed models. The same selection can start again offline.

- **Text** detects the source language. Choose the destination, then type or paste up to 10,000 characters. Short texts translate automatically. For longer passages, use **Translate** or Ctrl/Command + Enter. Select a suggested alternative to put it in the output box.
- **Files** accepts one file up to 20 MB. The app lists the file types supported by the installed engine. Download the result before closing the page or restarting. Complex layouts, scanned pages and embedded images may need manual work. Try a short extract first.
- **Glossary** lets you specify up to 200 preferred translations for text and files in the current tab. Clear or change these entries if you switch translation direction. Reloading clears the glossary.

## Languages

Open the app settings in Umbrel and edit **LANGUAGES**. Save the change and let the app restart. For example, use `en,de,fr,ja` for English, German, French and Japanese. Select at least one language besides English. The app includes English automatically because many language pairs use it as an intermediate step.

The default is `en,de,es,fr,it,nl,pl,pt` for English, German, Spanish, French, Italian, Dutch, Polish and Portuguese. For all 50 languages, enter `all`. This takes considerably more bandwidth, storage and memory. Add only the languages you use on smaller devices.

| Code | Language | Code | Language |
| --- | --- | --- | --- |
| `ar` | Arabic | `ko` | Korean |
| `az` | Azerbaijani | `ky` | Kyrgyz |
| `bg` | Bulgarian | `lt` | Lithuanian |
| `bn` | Bengali | `lv` | Latvian |
| `ca` | Catalan | `ms` | Malay |
| `cs` | Czech | `nb` | Norwegian |
| `da` | Danish | `nl` | Dutch |
| `de` | German | `pb` | Portuguese (Brazil) |
| `el` | Greek | `pl` | Polish |
| `en` | English | `pt` | Portuguese |
| `eo` | Esperanto | `ro` | Romanian |
| `es` | Spanish | `ru` | Russian |
| `et` | Estonian | `sk` | Slovak |
| `eu` | Basque | `sl` | Slovenian |
| `fa` | Persian | `sq` | Albanian |
| `fi` | Finnish | `sv` | Swedish |
| `fr` | French | `sw` | Swahili |
| `ga` | Irish | `th` | Thai |
| `gl` | Galician | `tl` | Tagalog |
| `he` | Hebrew | `tr` | Turkish |
| `hi` | Hindi | `uk` | Ukrainian |
| `hu` | Hungarian | `ur` | Urdu |
| `id` | Indonesian | `vi` | Vietnamese |
| `it` | Italian | `zh` | Chinese (Simplified) |
| `ja` | Japanese | `zt` | Chinese (Traditional) |

New selections use the [Argos model index](https://github.com/argosopentech/argospm-index/tree/ff90de60728f7c1338ff6b75974e4c89b2442d22) and [MiniSBD sentence models](https://github.com/LibreTranslate/MiniSBD/releases/tag/v0.0.1). The installer downloads only the missing files from argos-net.com and GitHub release storage. The package fixes the filenames for all models and checks the SHA-256 digests of the default set. Optional models outside that set rely on the upstream HTTPS hosts. Deselected models remain cached for reuse. API codes can differ from the setting, so use the codes returned by `/languages` in requests.

## Local API

Choose **API → Run example** to try an authenticated request in the browser. The following example also works in the developer console on this app's page.

```js
const response = await fetch('/translate', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({q: 'Good morning!', source: 'en', target: 'de'})
})
console.log(await response.json())
```

The same origin serves `GET /languages`, `GET /health`, `GET /frontend/settings`, `POST /detect`, `POST /translate`, `POST /translate_file` and the resulting download paths. See the [API documentation](https://docs.libretranslate.com/guides/api_usage/) for payloads. Umbrel login protects all routes by default. A standalone client without an Umbrel session cannot use them. Keep login enabled and avoid exposing port 18523 publicly. The engine does not require its own credentials.

## Data and maintenance

- The model installer writes to `data/models` and reports progress in `data/status`. Both directories are excluded from backups. A restore needs the internet to rebuild missing models. To clear unused models, stop the app, clear the contents of the model cache and start it again.
- The web server and translation engine run as unprivileged users on separate networks from the downloader. The engine reads cached models on an internal network and has no direct internet route. The proxy does not keep an access log.
- Uploads and translated downloads use temporary memory-backed storage. The engine periodically removes older files. Stopping the app clears this storage. The interface keeps no translation history and stores only the display theme locally.
- If setup stalls, check storage space, DNS, access to the two model hosts and the selected codes. See the `models` service log for failed files. If a translation runs out of memory, try a shorter text or a smaller document.

## Source and credits

The original [translation service](https://github.com/LibreTranslate/LibreTranslate/tree/v1.11.0) is distributed under [AGPLv3](https://github.com/LibreTranslate/LibreTranslate/blob/v1.11.0/LICENSE) by its contributors. The engine uses [Argos Translate](https://github.com/argosopentech/argos-translate). The [Docker image](https://hub.docker.com/r/libretranslate/libretranslate) is pinned for AMD64 and ARM64. This directory contains the separate package, web client and setup code. See the project's [trademark guidelines](https://github.com/LibreTranslate/LibreTranslate/blob/main/TRADEMARK.md) and report packaging issues in the [community store](https://github.com/dennysubke/dennys-umbrel-app-store/issues).
