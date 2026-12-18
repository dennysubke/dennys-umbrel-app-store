# Contrack on Umbrel

[Contrack](https://github.com/arvarik/contrack) is a personal address book. Keep a timeline of calls and notes, attach files, and set reminders for the people you want to see again. Pulse brings birthdays and follow-ups together. Two search models run on Umbrel without an API key.

## Getting started

1. Open Contrack from Umbrel. The default address is [https://umbrel.local:3210](https://umbrel.local:3210). Use your device’s local hostname and follow Umbrel’s instructions to trust its HTTPS certificate. The browser needs a secure connection for file imports and passkeys.
2. Select **Secure this instance** after entering your email, a username and a unique password. This first account is the administrator. You can add a passkey or choose **Not now**. No email server, subscription or external account is required.
3. Add a person under **Network** or open **Settings → Import**. Use **Apple** for any vCard file, including an Android export. Choose **Google** for Google CSV or **LinkedIn** for Connections.csv. Review suggested matches before merging them.
4. Open a contact, save a note and add a follow-up date. Check **Pulse** for the reminder. You can export your contacts as vCard, CSV or JSON.

## Access and privacy

Umbrel login protects all routes, including invitations and the API. Contrack also checks its own accounts. Keep both sign-ins enabled during setup. To add someone later, use **Settings → Administration → Accounts**. Only invite people who can reach the server. Never share your Umbrel password. Each account sees its own address book, but an administrator can export data and download snapshots for the whole instance.

The app advertises your device’s local HTTPS address for passkeys and links. Remote MCP clients and external sign-in callbacks may need a separate HTTPS origin and access through the Umbrel login. This package does not publish an internet endpoint.

- **Maps** use OpenFreeMap tiles. You can place pins manually. Leave **GEOCODING_DISABLED** set to **true** in Umbrel to prevent automatic address lookups. If you set it to **false**, Contrack can send existing and new contact addresses to OpenStreetMap’s Nominatim service.
- **Site icons** can send domain names to Google’s favicon service. Linked photos and link previews may contact the original host.
- **AI and sync** are optional. A provider you configure can receive notes, contact details or messages. Review [what leaves your server](https://github.com/arvarik/contrack/blob/v2.0.6/docs/privacy.md) before connecting services.

## Backups and recovery

Umbrel keeps the entire Contrack data directory under `data/contrack`. For a complete manual backup, stop the app and copy this directory to a separate, protected device. Restore it as a unit with the app stopped. Keep it writable by UID and GID 1000.

| Path | Contents |
| --- | --- |
| `curator.db` and SQLite side files | Accounts, contacts, notes, reminders and settings |
| `uploads/` | Photos, attachments and cached media |
| `secret.key` | Generated when needed to encrypt saved credentials. Keep this key with its matching database. |
| `backups/` | Database snapshots and verification results |

**Settings → Administration → Backups** lets you create and download a verified database snapshot. Snapshots omit uploads and the credential key. The database and snapshots contain readable personal data. Protect all copies. For a database-only restore or a lost admin password, see the [maintenance guide](https://github.com/arvarik/contrack/blob/v2.0.6/docs/self-hosting.md). The web container on Umbrel is `denny-contrack_web_1`.

## Package details

The [2.0.6 release](https://github.com/arvarik/contrack/releases/tag/v2.0.6) by Arvind Arik runs as a single non-root service on its own Docker network. Umbrel serves HTTPS. The upstream image includes a health check, SQLite migrations and the local models. The package pins the Linux AMD64 and ARM64 image index. No host ports, Docker socket or devices are mounted.

[AGPL-3.0-only](https://github.com/arvarik/contrack/blob/v2.0.6/LICENSE) · [Original icon and demonstration images](https://github.com/arvarik/contrack/tree/v2.0.6/docs) · [Store gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-contrack) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/arvarik/contrack/issues)
