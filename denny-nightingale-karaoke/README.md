# Nightingale Karaoke on Umbrel

A karaoke player with vocal separation and pitch scoring

This is the karaoke player by rzru, not the monitoring service by ccfos. Open it through Umbrel and choose Continue. The first setup needs internet access and several gigabytes of free space. Keep the app running while it installs its tools and models. Analysis uses CPU only.

The Music folder in Umbrel Files is mounted read-only at /songs. This package pins that folder on startup. Add recordings you have permission to use, rescan, and analyze a track before adding it to the queue. Use HTTPS with a trusted certificate for microphone scoring. The queue at /q also requires Umbrel login. Singer profiles are not separate security accounts.

Stop the app before backing up or restoring data/karaoke. Preserve ownership and back up your original Music folder separately. The app stores profiles, scores, settings, model downloads and generated files under /data.
