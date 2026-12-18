# It's a Plan on Umbrel

Organize tasks on a Kanban board, schedule them on a timeline and collect ideas on shared notes boards. This package runs [It's a Plan Community 2.0.0](https://github.com/croffasia/itsaplan/releases/tag/v2.0.0) by Andrii Poluosmak. It includes a single workspace with multiple teams and projects. You can use the tracker without an AI account or a license key.

## First use

1. Install **It's a Plan** from Denny’s Umbrel Community Store. The first start downloads several images, prepares the database and creates the attachment bucket.
2. Open the app from Umbrel over HTTPS. On a device named `umbrel` the URL is [https://umbrel.local:3476](https://umbrel.local:3476). Use the name shown by your Umbrel and trust its local certificate on the client. The app needs HTTPS to keep you signed in.
3. Register with your name, email and a new password. The first account administers the instance. Open **God mode** to review registration, invites and email settings. Configure an email provider before relying on password reset emails.
4. Create a project in your workspace or import one from Linear, Trello or Plane. Add an issue and drag it to the next column as you work. Add dates to see it on the timeline.

Umbrel login protects all routes, including first use, shared links, webhooks and the API. People and external clients need a way through that login as well as any access granted by the app. Keep the Umbrel login enabled during setup. The configured origin uses the local certificate name. Direct IP addresses, plain HTTP and alternate hostnames can break sign-in or callbacks.

## Data and recovery

| Umbrel app data | Contents |
| --- | --- |
| `data/postgres` | Accounts, projects, issues, document text, settings and file metadata |
| `data/rustfs` | Attachment and image bytes |
| `data/backups` | PostgreSQL dumps before pending migrations on an existing database |

Use Umbrel backups for the entire app and retain the Umbrel recovery information. If making a manual copy, stop the app first and copy all three directories together. The database and object store must match. Umbrel derives a separate key for stored credentials, a session secret, database passwords and storage credentials. Restoring a data directory with different keys can prevent login or make stored provider credentials unreadable.

The migration service keeps pre-upgrade dumps for 30 days by default. These dumps cover the database only. A first installation or a restart without new migrations creates no dump.

## How it runs

- Umbrel terminates HTTPS on port 3476. An internal NGINX gateway serves Next.js at the root and forwards `/api/` to the Bun API with the prefix removed. OAuth discovery routes also reach the API. The web service streams media from the API.
- PostgreSQL and RustFS each use an internal Docker network. A separate application role owns the database. The one-time migration and bucket jobs exit successfully before the API starts. The worker handles notifications, imports and schedules. The Telegram bot waits for configuration.
- No service publishes a separate host port. No host paths outside this app, Docker socket or provider keys are required. The package uses upstream images pinned by multi-platform digest for Linux AMD64 and ARM64.
- Anonymous usage reporting is disabled. Optional integrations such as email, Telegram and model providers can send data off the device. Configure only the providers you intend to use. The external coding runner is a separate client and does not run on the Umbrel host.
- The package does not configure Web Push keys. External webhooks and OAuth clients need to be able to reach the configured HTTPS address and authenticate through Umbrel.

[Upstream guide](https://github.com/croffasia/itsaplan/blob/v2.0.0/docs/self-hosting.md) · [Source and license](https://github.com/croffasia/itsaplan/blob/v2.0.0/LICENSE) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
