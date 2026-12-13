# Lumio on Umbrel

A photo and video gallery for client feedback and delivery

## First sign-in

1. Install Lumio from Denny’s Community Store. Leave the first installation running while your Umbrel builds the app from source. It needs internet access and several GB of free disk space for the build and its cache.
2. Open Lumio from the Umbrel dashboard. Trust the Umbrel local certificate authority on devices you use with the gallery. The default HTTPS address uses your Umbrel hostname and port **7429**.
3. Sign in as **admin@lumio.local** with the password in **Default credentials**. Set a new password under **Account** and save it in your password manager. The initial owner is created only on a fresh database.
4. Create a gallery and drop in a few photos. Wait for the previews to appear. Choose the cover, allowed download sizes and access settings, then publish the gallery.

## Client review

For a private shoot, turn off public access and create a separate link for each reviewer. Enable comments or selections on that link. Set a password on the link itself if you need one. A gallery password alone does not protect an individual access link. You can also set an expiry date or revoke the link. A visitor can use the link without signing in to Umbrel.

The default address works on your LAN. For remote sharing, first configure an HTTPS reverse proxy that preserves the original Host and query string, supports WebSocket upgrades and accepts large PUT requests. Point it at the app's HTTPS port. Set **LUMIO_PUBLIC_ORIGIN** in the app settings to the external origin, such as `https://photos.example.org`, without a path. This becomes the address for the studio and signed media transfers. Clear it to return to the LAN address. Keep the database and storage ports private.

Email is optional. Configure the SMTP host, port, authentication and sender for invitations or password resets. Use your account settings to replace the initial local address with a mailbox you can verify. Without email, copy and share links manually.

## Storage and resources

The [upstream requirements](https://github.com/markusthiel/lumio/blob/v0.101.1/docs/REQUIREMENTS.md) suggest 4 GB of RAM for small photo galleries and 8 GB for video. Allow additional headroom for the first build. The CPU worker runs one heavy job and one light job at a time by default. Increase **WORKER_CONCURRENCY** only if you have spare memory and CPU capacity. Optional ML auto-tagging, GPU acceleration and multi-studio billing are outside this package.

The movable `data` folder contains PostgreSQL (accounts and gallery metadata), RustFS (originals, previews and exports) and Redis (jobs). Use a full Umbrel backup that preserves the app data and installation seed. For a manual copy, stop the app first and restore all three directories together. Retain original media separately. The source cache can be rebuilt.

## Package details

The first start verifies the SHA-256 of the [Lumio 0.101.1 source archive](https://github.com/markusthiel/lumio/tree/398e76df81ddcd34dd9db6ee1a4eb8937f3255ee). Docker builds the API, frontend and worker natively on AMD64 or ARM64. This package pins base images, uses Node.js 22, installs the frontend lockfile and loads Inter from Lumio’s own assets. The proxy routes the studio, API, WebSockets and signed object transfers through one HTTPS address. RustFS keeps the bucket private and clears abandoned multipart uploads after seven days.

[Lumio documentation](https://lumio-app.de) · [Upstream license and copyright](https://github.com/markusthiel/lumio/blob/v0.101.1/LICENSE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
