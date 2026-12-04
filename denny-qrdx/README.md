# QRdx on Umbrel

A QR code editor with editable destinations and scan statistics

Open QRdx from the Umbrel dashboard and choose a content type in the playground. Enter the text or link, style the preview and download the code. A static code embeds its content and works after printing even if the Umbrel is offline.

## Installation

The community package builds the original web and schema images from the December 4, 2026 source snapshot. Allow at least 8 GB of memory for Docker during the first build. Installation needs internet access to download the verified source, build images and dependencies. Docker caches the build layers. A source update or a change to the public address triggers a new build.

## Sign in and publish dynamic codes

Open **QRdx → App settings → Advanced** and choose one sign-in provider.

| Method | Settings | Provider setup |
| --- | --- | --- |
| Email codes | `RESEND_API_KEY`, `EMAIL_FROM` | Verify the sender domain in Resend. |
| GitHub | `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | Set the callback to your QRdx origin followed by `/api/auth/callback/github`. |
| Google | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Register a web client with your HTTPS origin and the redirect URI ending in `/api/auth/callback/google`. |

Save the settings and sign in to create your account. To administer the instance, add your own verified account address to `ADMIN_EMAILS`, apply the settings and open `/admin`.

The default origin is the Umbrel HTTPS hostname on port 8923. Clients on the LAN must trust Umbrel's certificate authority. For public scans, connect a permanent HTTPS domain to the Umbrel gateway, enter that origin in `QRDX_PUBLIC_ORIGIN`, then use it to sign in and create codes. Preserve the request's host and protocol at the reverse proxy. Set the origin before printing a dynamic code. The printed code keeps the origin it was created with, and scanners must be able to reach it.

## Storage and backups

PostgreSQL stores accounts, destinations, hosted pages and scan records in `data/postgres`. Back up the app through Umbrel, or stop it before taking a filesystem copy. Keep the Umbrel recovery material for its derived credentials. If you enable file uploads, back up the corresponding R2 bucket separately. QRdx documents the bucket's permissions and CORS policy in its file-storage guide.

This package uses the upstream self-hosted defaults and plan limits. The open-source editor and dynamic code features run without an enterprise license. The `2026.12.4` package version identifies the source snapshot used for this integration.

[Upstream source and licenses](https://github.com/qrdxinc/qrdx/tree/12caedd41121c7db69d3fe13fe5e5d8128bb6c14) · [Self-hosting guide](https://qrdx.dev/docs/self-hosting) · [File-storage guide](https://qrdx.dev/docs/files)
