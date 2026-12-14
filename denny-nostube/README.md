# Nostube Server on Umbrel

A self-hosted Nostr video channel with its own relay and storage

## Set up your channel

1. Open Nostube Server from the Umbrel dashboard. Trust the Umbrel HTTPS certificate on the device you use. The normal Studio entry point is [https://umbrel.local:18280/admin](https://umbrel.local:18280/admin). Use your own Umbrel hostname if it differs.
2. On **Register the admin**, paste the password from the Umbrel app credentials into **Setup token**. Choose and save a separate Studio password. The token is consumed after registration. Use your new password on later visits.
3. Choose **Channel identity** to let the server create a Nostr key, or **Own identity** to use an existing signer. With a channel identity, save a secure copy of the key from **Server → Account**. Anyone with the key can sign as your channel.
4. Keep **Private** selected, enter the channel name and finish. The instance restarts briefly while it applies the writer list. In **Content → Upload**, select a small MP4 or WebM, set a title and choose **Upload and publish**. **View site** opens the channel homepage at `/`.

## Access and publishing

Umbrel login protects the site, Studio, relay and media. Studio also checks its own admin session. Keep the Umbrel login enabled. Anyone with access through that login can view the channel and read its media. Private publishing controls distribution to other servers. It does not encrypt the videos.

The integrated Nostr relay and Blossom store serve your channel on the same HTTPS address. No other Umbrel app, domain registration or router port forwarding is required. External relay clients, feed readers and embedded players without a valid Umbrel session cannot fetch private content. This package runs the [creator server](https://flox1an.github.io/nostube/server/). The separate global video browser is available at [nostu.be](https://nostu.be).

The server records its HTTPS address on first start. Keep using that hostname and port. Changing the hostname later requires planning for existing media links and signed events. Back up the instance before moving it. Some sign-in methods and profile lookups use external relays. Enabling mirrors or public distribution can send videos and signed events outside your network. Removing a local video cannot recall external copies.

## Storage and recovery

The app keeps its settings, session secrets, signing material, relay database, branding and videos under `data/`. Browser conversion can use substantial memory. The default local reserve is 5 GiB and the per-file limit is 4 GiB. See **Server → Storage** for quotas and **Server → Statistics** for usage. S3 is optional. Moving videos to S3 requires a separate backup of the bucket and the upstream app cannot switch back to local-only storage after enabling S3.

Use Umbrel backups. For a manual backup, stop the app and copy the entire data directory, including `secrets.toml`, `signer.key` if present, `relay.sqlite`, `blossom/` and `branding/`. Keep the backup private. Restore it together with its original ownership and permissions. A database copy alone cannot restore the channel.

For a forgotten Studio password, stop the app, back up the data and run the [upstream offline reset](https://flox1an.github.io/nostube/server/operations) using the installed server image and the same data directory. Keep the one-time token printed by that command. Restart the app, open `/admin` and use the reset token to choose a new password. The initial Umbrel token stays spent.

## Package and verification

The server reports version 0.2.3 in its [Cargo manifest](https://github.com/flox1an/nostube/blob/3ca25470984bfeab0b971ecae65c424493d4e18e/apps/server/Cargo.toml). The pinned tree includes later upstream changes to site security headers and signer handling. A separate [native build](../.github/tests/nostube-build) compiles the creator site, Studio, player and Rust binary on AMD64 and ARM64. It fills in two missing optional npm lock entries and adapts initial registration for Umbrel, keeps the token out of startup logs and names the Studio session cookie separately.

The [runtime image](hooks/build/Dockerfile) verifies the compressed executable against the [architecture-specific checksums](https://github.com/dennysubke/dennys-umbrel-app-store/blob/7add6aa20c28accfded58173f38500c95a3e5eeb/SHA256SUMS). No Rust or Node.js compilation runs on your Umbrel. The service runs as UID 1000 without capabilities or direct host ports, with a read-only root filesystem.

The [integration test](../.github/tests/nostube) installs the package on a disposable umbrelOS host, opens the HTTPS dashboard, creates a private channel, uploads a test clip and checks relay events, playback, partial downloads and RSS before and after restart.

[Source](https://github.com/flox1an/nostube) · [License](hooks/build/LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-nostube) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
