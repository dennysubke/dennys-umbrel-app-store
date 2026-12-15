# Flotilla on Umbrel

A Nostr chat app with community spaces, threads and calls

## First use

1. Install Flotilla and allow a few minutes for the first build. Open it from your Umbrel dashboard over HTTPS, usually at `https://umbrel.local:18281`. Trust your Umbrel certificate on the device first.
2. Select **Log in** to use an installed Nostr extension. For a remote signer, open **More ways to log in → Log in with Remote Signer**. Check the site and signing permissions on your device before you approve a connection.
3. For a new identity, choose **Create an account**. The arrow next to email signup offers **Generate a key**. Store a backup privately before you clear browser data or change devices. Prefer a signer when you already have a key.
4. Choose **Browse spaces** to search for communities. To use an invitation, choose **Add Space → Join a space** and paste the link. Room access and moderation are controlled by each space.

## Where your data lives

Umbrel serves the web app behind your dashboard login. Your browser stores sessions, preferences, read markers and a local SQLite event cache. Anyone with access to that browser profile may be able to use your identity. Use **Log Out** in Flotilla before leaving a shared device. Logging out of Umbrel or uninstalling this package does not clear browser data. Back up your identity separately from Umbrel.

The browser talks to Nostr relays, profile indexers and media providers. They receive your requests and can see your network address. A new profile or public post can be replicated across relays. Uninstalling Flotilla cannot remove copies. Email sign-in, scheduled publishing, uploads, calls, hosting and wallet features can involve additional services. Some spaces restrict access or charge fees. Calls need a compatible space and browser permissions. No relay, call server, Bitcoin node or Lightning node is bundled or required for installation.

The package removes the hosted site's analytics, keeps read markers local and skips automatic enrollment in the support space. Opening Home no longer requests a signed session with the commercial hosting service. The optional **Hosting** settings still contact the provider. Links generated here use the current Umbrel address. Share a space's relay address or invitation code separately with people who cannot open your Umbrel.

## Package details

The [build recipe](hooks/build/Dockerfile) checks the source archive for [Flotilla 1.16.0](https://github.com/coracle-social/flotilla/tree/dcebecda5edf24847698dfef6211cd019096b234), pins pnpm and uses the frozen lockfile without dependency install scripts. The web build runs offline. On AMD64 and ARM64, a read-only, unprivileged Nginx container serves the static client on an internal network. Only the Umbrel proxy exposes the UI. The web manifest, SQLite worker, notification icon and [MIT license](https://github.com/coracle-social/flotilla/blob/dcebecda5edf24847698dfef6211cd019096b234/LICENSE) are included. Page previews use the app's static metadata.

[Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-flotilla) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
