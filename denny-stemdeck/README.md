# StemDeck on Umbrel

[StemDeck 0.22.6](https://github.com/stemdeckapp/stemdeck/releases/tag/v0.22.6) turns a recording into separate tracks for vocals, drums, bass, guitar, piano and the remaining instruments. To learn a part, listen to it on its own, slow down a section and loop it. Then mute that track and play along with the band.

## First session

1. Install **StemDeck** from Denny’s Community Store. Keep several gigabytes free for the build, model downloads and music. The first installation builds a CPU image on your device and can take several minutes. Leave it running until Umbrel finishes.
2. Open the dashboard tile over [HTTPS](https://umbrel.com/support/basics/accessing-your-umbrel-over-https). The default address is [https://umbrel.local:18957](https://umbrel.local:18957). Use your device’s hostname if it differs. Trust the Umbrel certificate on your client for audio processing and microphone access.
3. Drop a short WAV, MP3 or FLAC file into the studio. Select **All** and **Extract stems**. The first job downloads the Demucs model. A full song can take several minutes on a low-power CPU. An instrument that is absent from the source may have a nearly silent track.
4. Open the song in **Practice**. Use **S** to hear a part on its own and **M** to mute it. Switch to **Advanced** to record or mix. Keep a separate copy of the original recording and export any tracks you want to use elsewhere.

## Access and data

Keep **Require Umbrel login** enabled. StemDeck has no separate accounts. Everyone who can open the app can change its settings and delete songs from the same library. The web service has its own Docker network. Only Umbrel’s authenticated proxy connects it to the dashboard. No extra host port, hardware device or shared media directory is required.

Use recordings you have permission to process. Separation happens on your Umbrel. The app needs internet access to install and fetch model weights. Artist and lyrics lookups can send names and titles to external music services. Online search and link imports are disabled by default. Some choices, including library organization, are kept in the browser.

The app’s managed data folder contains the library in `jobs/`, downloaded weights in `models/`, settings in `settings.json` and working files in `cache/`. Automatic deletion starts disabled. Stop the app before copying its data folder for a backup. In Umbrel’s app settings you can limit the queue of pending uploads and adjust the number of OpenMP threads. The default is two threads.

## Packaging and updates

The [upstream Docker workflow](https://github.com/stemdeckapp/stemdeck/blob/v0.22.6/.github/workflows/docker-publish.yml) targets Linux AMD64. This community package builds natively on Linux AMD64 and ARM64 without a GPU runtime. The [Dockerfile](hooks/build/Dockerfile) checks the source archive, uses the upstream dependency lock and selects CPU PyTorch wheels. Its build context is limited to that directory, which Umbrel refreshes during updates. Your music is outside the build context.

The server runs as UID and GID 1000 with a read-only root filesystem. The [integration test](../.github/workflows/stemdeck.yml) installs the package on a disposable umbrelOS host, verifies login and HTTPS, splits an original test signal, streams all six tracks and reopens the song after a restart.

[Source at the packaged revision](https://github.com/stemdeckapp/stemdeck/tree/f67b57179e57dddf3db26ef456e295c9bc69903a) · [AGPL-3.0-only](https://github.com/stemdeckapp/stemdeck/blob/v0.22.6/LICENSE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
