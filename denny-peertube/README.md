# PeerTube on Umbrel

A federated video platform for uploads and live streams

Open PeerTube from the dashboard. On first launch, confirm your permanent address with the password under **PeerTube → App settings → Default credentials**. Sign in as **root** with the same password. Set your own account email and update the instance contact email in **Administration → Settings**. Both initially use `root@` followed by your chosen hostname.

## Choose where your channels live

- **Home network.** Use the local HTTPS address shown during setup, for example `https://umbrel.local:8871`. Trust the Umbrel local certificate on your devices. You can upload and play videos locally. ActivityPub federation is disabled.
- **Public domain.** Choose the final DNS hostname on the first launch, for example `video.example.org`. PeerTube creates permanent account, channel and video identifiers from this address. Provide HTTPS on port 443 and forward all paths to the Umbrel HTTPS endpoint on port 8871. Preserve the public Host header and WebSocket upgrades, allow large streaming uploads and byte-range responses, and use your Umbrel hostname and CA for TLS to the origin. Make sure the public domain resolves from both your viewers' devices and the server.

The dashboard shortcut opens the selected address after every restart. PeerTube treats a change of hostname, protocol or public port as a different instance. Choose the public domain at first launch if you plan to federate.

## Publish and broadcast

Upload from **Publish** and select a channel and visibility. Studio is enabled for trimming footage or adding an intro and outro. Video transcoding runs on the Umbrel and can take time on a small device. Keep enough free space for the source upload, temporary files and each enabled resolution.

For live video, enable live streaming in PeerTube administration and create a live from **Publish**. Use the RTMP server URL and private stream key shown by PeerTube in your encoder. TCP port **19355** carries ingest. For broadcasts from outside your home network, forward that port separately or connect your encoder over a VPN. RTMP is unencrypted. Viewers watch over the regular HTTPS address.

## Email and backups

For account recovery and notifications, enter your SMTP host, port, TLS mode, sender and credentials in Umbrel's advanced app settings. Verify delivery before opening sign-ups or requiring email verification.

Back up the entire app with Umbrel. PostgreSQL holds accounts, channel identities and video metadata. The media directory holds the videos, thumbnails and captions. The configuration directory holds the permanent origin and administrator settings, and Redis persists queued work. Restore these together with the original Umbrel secrets and address.

[PeerTube documentation](https://docs.joinpeertube.org/) · [Docker installation guide](https://docs.joinpeertube.org/install/docker)
