# 1time.io on Umbrel

A private way to share passwords and files with expiring links

## Send your first link

1. Open **1time.io** from your Umbrel dashboard over HTTPS on port **8495**. Follow [Umbrel’s HTTPS guide](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) on each device that needs to open a local link. Use a trusted certificate. There is no separate 1time.io account.
2. Choose **Text secret** or **One-time file**. Enter a message or choose files. Multiple files are bundled into a ZIP. The total limit is about 250 MB. Leave room in the browser and on your Umbrel for the encrypted upload.
3. Choose an expiry and a view or download limit. The defaults are five days and one retrieval. For an extra check, choose **Set passphrase** and communicate the passphrase separately.
4. Choose **Create one-time link** and copy the entire link, including the part after `#`. Send it only to the intended recipient. Opening the confirmation page alone does not consume a view. Revealing the message or starting the download does.

For the reverse flow, choose **Request a secret**, optionally add a question and send the generated request link. Anyone with that link can answer it once. Return to the same browser profile at the same address to open the reply. Clearing site data or closing a private browsing session may lose access to the answer. **My Secrets** tracks shares in this browser and lets you revoke an unused link.

## Who can open a link?

Umbrel login protects the home page, upload forms, link creation, requests, revocation and My Secrets by default. Leave **Require Umbrel login** enabled. Disabling it lets anyone who can reach the app create shares and use disk space.

Recipients need the complete link and access to the HTTPS address it contains. They do not need your Umbrel password. Addresses on your LAN generally work only inside that network. Creating a link does not publish your Umbrel on the internet. This package sets up no public domain, relay or tunnel. It runs the self-hosted web client and API locally.

The gateway exempts only the recipient pages (`/v/`, `/f/`, `/r/`), their static assets and four API routes. The two reads (`get` and `getFile`) and `answer` use the credentials derived by the client from the link. The `secretStatus` endpoint accepts item IDs to check request status and fetch an encrypted note. Treat IDs and links as private. Native clients that cannot sign in to Umbrel cannot create links through this gateway.

## What stays on disk?

The browser encrypts each payload before upload. The app removes it from active storage after the last allowed retrieval or expiry. A recipient can copy or save the content. On touch devices the client may keep an encrypted copy of a message without a passphrase or a small file so it can be reopened locally for up to ten minutes. Deleting a server record cannot erase browser data or copies in backups.

| Directory | Contents |
| --- | --- |
| `data/redis` | Redis append-only files for encrypted messages, request state, counters and file metadata |
| `data/files` | Encrypted file payloads |

Both directories survive app restarts. Stop the app before a manual backup and keep both directories together with their ownership and permissions. Restore only a matching pair with the app stopped. Protect backups and your Umbrel recovery information. Restoring an older snapshot can make a previously consumed link usable again before its expiry. Rotate sensitive credentials if this happens.

## Package details

The web service, Go API and Redis run as UID and GID 1000 on internal networks, without published Docker ports. The gateway handles HTTPS. The web image retains upstream security headers and request limits. The local nginx configuration turns off access logging and disk buffering of proxied responses. Redis uses a separate password derived by Umbrel and syncs each change to its append-only log. The images are pinned to public multi-platform indexes for AMD64 and ARM64.

[Upstream release](https://github.com/shingrus/1time.io/releases/tag/v1.5.2-fresh-gopher) · [Self-hosting](https://github.com/shingrus/1time.io/tree/v1.5.2-fresh-gopher#self-hosting) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-1time) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
