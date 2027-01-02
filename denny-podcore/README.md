# PodCore on Umbrel

A podcast player that saves new episodes on your Umbrel

## First start

1. Open PodCore from the Umbrel dashboard. Use the local HTTPS hostname on port 18896. Trust your own Umbrel certificate on each device. PodCore checks the exact hostname, port and origin, so IP addresses, onion URLs and alternate domains will fail.
2. Keep **Require Umbrel login** enabled. Choose a unique PodCore admin password of at least 10 characters. Add shows now or skip this step. Sign in with that password when setup ends. Everyone with the password and Umbrel access shares the same library.
3. Search Apple Podcasts or add a public RSS URL in **Discover**. To import OPML, open **Settings**. Pick the latest ten episodes, a start date or the full archive on a show page. Enable **Auto-download** per show for future episodes. Check available disk space first.

## Listening and sharing

Search, charts, remote artwork and downloads use external services. The directory receives search terms and publishers receive requests for their feeds and files. Optional ntfy notifications require an HTTPS server and a private topic.

For a separate podcast player, open a show and use its RSS button. Only the token-protected feed and its audio under `/rss/` are exempt from the Umbrel sign-in prompt. The device must be able to reach and resolve the local hostname and trust the certificate. Keep the link secret. Revoke it from the show page to stop access. Changing the password invalidates all private feeds.

## Storage and backup

The app runs as UID/GID 1000 with a read-only container filesystem and a writable private `/data` mount. It has no published Docker ports or access to other Umbrel files. The app proxy handles HTTPS access. The image includes its own health check.

Stop PodCore before copying its entire `data` directory. Keep the SQLite database, covers and `audio` folder together. Treat backups as sensitive because they include account data, sessions and feed tokens. Restore the complete folder with the same permissions while the app is stopped, then verify sign-in and playback. An OPML export only moves subscriptions.

Version **2027.1.2** identifies the [January 2 source snapshot](https://github.com/ItsNoted/PodCore/tree/4127fbc32301c4b559b925059be3fdb444b576c4). The image uses the upstream commit tag and the digest of the two-platform index. See the [upstream security status](https://github.com/ItsNoted/PodCore/blob/4127fbc32301c4b559b925059be3fdb444b576c4/SECURITY-STATUS.md) and [attribution](NOTICE).
