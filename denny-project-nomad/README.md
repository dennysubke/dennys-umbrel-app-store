# Project NOMAD on Umbrel

Install **Project NOMAD** from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). This package uses the [community build](https://github.com/dennysubke/project-nomad-umbrel) of [Project NOMAD 1.35.3](https://github.com/Crosstalk-Solutions/project-nomad/releases/tag/v1.35.3) on Linux AMD64 and ARM64.

## First use

1. Open the app from Umbrel over HTTPS. Keep **Require Umbrel login** enabled. Anyone who can reach the Command Center can change its settings and download or remove content.
2. Open the Kiwix reader to try the included English Wikipedia sample. Use **Easy Setup** or **Content Explorer** to choose more material while online. Start with one small collection and check the download completes.
3. Download a base map and your regions of interest in map settings. Open Kolibri to finish its separate setup, create a local administrator and import a channel for offline lessons.
4. For local chat, download a small model in the model settings. Document search also needs an embedding model. Ollama runs one model at a time on the CPU. The Umbrel app setting OLLAMA_KEEP_ALIVE controls when it releases memory.
5. Test the content you need with your internet connection disconnected and the local network running. Keep Umbrel powered on. External links, new downloads and online updates still require internet access.

## Resources and storage

Allow room for the service images and leave free space for downloads and temporary files. Large maps, full Wikipedia editions and course channels can each take tens of gigabytes. AI memory use depends on the model and context size. Leave models uninstalled if you only need reference material.

| Data directory | Contents |
| --- | --- |
| content | ZIM archives, maps, uploads and download state |
| mysql | Command Center database and preferences |
| redis | Background job queue |
| kolibri | Courses, accounts and progress |
| ollama | Local model files |
| qdrant | Document search index |

Stop the app before copying the entire data directory. Keep an Umbrel backup that includes your app secrets. Check backup capacity before downloading large collections. Removing the app can remove all its data.

## Umbrel integration

The Umbrel proxy serves the Command Center, Kiwix at /library/ and Kolibri at /learn/ on HTTPS port 53846. No database or inference API is published on the host. A pre-start hook creates private data directories. Umbrel derives the application key, MySQL passwords and Redis password separately for each installation.

Umbrel manages the bundled services and software updates. The app can update its downloaded content. This build omits the Docker socket, host monitoring, GPU passthrough and the Supply Depot installer. Features that require managing additional containers are unavailable. Creator Packs that require the official release key are unavailable. The connectivity check uses the endpoint in advanced settings unless INTERNET_STATUS_TEST_URL overrides it. Only import content and models from trusted sources.
