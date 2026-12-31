# BirdNET-Go on Umbrel

A local bird call identifier for network microphones

## Listen to a network source

Open BirdNET-Go via Umbrel and choose a stream in the setup wizard. Use a reachable LAN address, not localhost. Pick the actual monitoring location for seasonal filtering. Allow the model to start and check audio activity before looking for detections. No microphone, host networking, device sockets or automatic discovery are required. No USB input is exposed. Do not enable a second TLS listener or change the internal web port.

## Privacy and storage

Monitor only places you have permission to record. Recordings can include human voices. Restrict access to your Umbrel, choose a retention limit and treat backups as private. Inference is local. Weather, image lookups, additional models and optional integrations can contact third parties. Keep telemetry and external publishing off unless intended. Audio and inference load scale with the number of sources and models.

Stop the app and back up the entire data directory, including configuration, SQLite database, models and clips. Restore both config and recordings with their original ownership while stopped. Use the same application version first.
