# Fugleramme on Umbrel

An illustrated bird frame for recent acoustic detections

## First flight

Open Fugleramme through the authenticated Umbrel proxy. Append `/admin` to the app address. Under **Detector**, enter a trusted BirdNET-Go API address accessible from the container and use **Test connection**, then **Save**. Use a dedicated account if Basic Authentication is required. A browser link protected by another Umbrel login is not a direct detector API. Do not remove authentication. Alternatively select a BirdWeather station, which sends requests to that external service. No detector, station or microphone is included.

Choose **Display** for the time window and species selection. Under **Frame** choose the web resolution and orientation. Return to **Kiosk** on a signed-in browser. Direct e-ink, GPIO, USB and host controls are not provided. The frame checks GitHub for updates; use Umbrel to update the installed app.

## Security and recovery

Use trusted HTTPS and keep the Umbrel login enabled. Set a separate admin password on the Security tab before sharing a display. Use only a trusted station. The private `/data` folder holds settings that may include a detector password. Stop the app before copying or restoring `data/config` and protect backups with encryption. Preserve owner 1000:1000, restart and verify the source and preview. Detection history stays at the source.

Illustrations and credits: [upstream artwork attribution](https://github.com/arnegiacomo/fugleramme/blob/v1.3.0/assets/ATTRIBUTION.md).
