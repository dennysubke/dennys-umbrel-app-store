# Primal on Umbrel

A Nostr client for custom feeds, articles and Lightning zaps

## First use

1. Install Primal from Denny's community store. The first build downloads the pinned source and dependencies. Allow a few minutes, especially on a Raspberry Pi.
2. Trust the Umbrel HTTPS certificate on your device. Open Primal from the Umbrel dashboard, usually at `https://umbrel.local:18271`. Your Umbrel login protects the web interface.
3. Browse the public feed, open **Reads**, or select **Get Started** to pair a mobile signer. Only scan a login code on your own trusted device. Check the permissions requested by the signer, especially any wallet access.
4. Under **Advanced login options**, choose **Browser Extension** (NIP-07), **Remote Signer** (NIP-46) or **Npub Login** for read-only access. Use a signer to keep your private key outside the web app. Never paste your secret key into an untrusted site.

The separate Primal account and passkey flow is bound to the upstream domain. Use the Nostr sign-in options above on your Umbrel. To send zaps, connect a compatible wallet and review spending permissions. No local Bitcoin node, Lightning node or Nostr relay is required.

## Network and storage

Umbrel serves the web client. The browser requests feeds from `wss://cache2.primal.net/v1` and connects to relays, upload providers and media hosts directly. They can see your network address and requests. Shared links and some services may open external sites. Use **Settings → Network** to choose a compatible Primal caching service and configure your relays. A standard Nostr relay cannot replace the cache. If feeds stay empty, check that your browser can reach the cache over secure WebSockets.

Browser storage holds local preferences, sessions and any connected wallet or signer information. Use a separate browser profile on shared devices. Signing out of Umbrel does not erase this data. Back up your keys separately. Uninstalling Primal does not clear browser storage or remove published events from relays. Review and revoke connections in your signer or wallet when you stop using them.

## Package

[Primal Web 3.0.134](https://github.com/PrimalHQ/primal-web-app/tree/17de99fb281ca56531604772763732c6ec189022) builds natively on AMD64 and ARM64. The [build recipe](hooks/build/Dockerfile) verifies the archive, uses the upstream npm lockfile with install scripts disabled and runs the production build offline. The preparation step moves a font preloader to a local script, records the source revision and fixes two relative editor icon paths.

Primal checks for a browser extension during startup. The package stops these retries once you select a login method so that a delayed guest fallback cannot clear your public key.

Only a non-root Nginx process runs in the read-only app container on a private Docker network behind Umbrel. It serves the client, the service worker and the upstream [MIT license](https://github.com/PrimalHQ/primal-web-app/blob/17de99fb281ca56531604772763732c6ec189022/LICENSE) at `/LICENSE.txt`. There is no local wallet server or user database.

[Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-primal) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
