# Open Archiver on Umbrel

A searchable email archive for messages and attachments

## Your first import

1. Install Open Archiver from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Allow a few minutes for the images to download and for database migrations. Plan for at least 4 GB of RAM and enough space for the mail, attachments, database and search index.
2. Trust the Umbrel HTTPS certificate and open the app from the dashboard. The usual address is `https://umbrel.local:8990`. Use the hostname shown by Umbrel. Create your own administrator account on the first visit.
3. Open **Archive → Ingestions** and add a source. To try the app without connecting an account, put a few `.eml` messages into a ZIP, choose **EML Import** and upload the ZIP. PST and MBOX files are also supported. The default request limit is 100 MB including upload overhead. Split large imports into smaller batches when possible.
4. Once indexing finishes, open **Search**. Try a word that only appears in an attachment. Open a result to inspect the message, check its integrity or download the EML file.

## Mailboxes and access

Connect a mailbox over IMAP or use a [supported provider](https://github.com/LogicLabs-OU/OpenArchiver/tree/v0.7.0/docs/user-guides/email-providers). Some providers require an app password, OAuth client or administrator approval. Check that the provider accepts the exact redirect URI shown by Open Archiver before choosing a browser-based OAuth flow. Some reject local domains.

Umbrel login protects setup, the UI and the API. A standalone API key cannot pass that outer login. The web service needs outbound access to reach your mail provider. Only the HTTPS proxy is exposed. PostgreSQL, Valkey and Meilisearch share a private network. Apache Tika processes supported attachments on a separate internal network.

The default sync excludes junk, trash and drafts. You can include them in the advanced app settings. File imports process the entire file. Message and source deletion is disabled by default. Keep your original mail until you have checked the archive and tested recovery.

## Backups and recovery

For a manual backup, stop Open Archiver in Umbrel and copy the entire app data directory with owners and permissions intact. Include all four directories in the same backup.

| Directory | Contents |
| --- | --- |
| `data/archive` | Encrypted messages and attachments |
| `data/postgres` | Users, source configuration and mail metadata |
| `data/valkey` | Persistent background queue |
| `data/search` | Full-text index, including message and attachment text |

Protect the backup as carefully as the original mail. The database and index contain readable information. Umbrel derives separate keys for mailbox credentials and archived files from its installation secrets. Keep the corresponding Umbrel recovery information securely and separately. A copy of the archive directory alone cannot recover the mail. For a manual restore, use the same Umbrel secrets, app ID and compatible image versions. Restore all directories while stopped and verify that an old attachment opens before resuming imports.

This package pins the [Open Archiver 0.7.0](https://github.com/LogicLabs-OU/OpenArchiver/releases/tag/v0.7.0) open-source image and its four dependencies by multi-platform digest for AMD64 and ARM64. The app runs as an unprivileged user and migrates its own database at launch. Initial imports use one mailbox worker and one indexing worker to limit memory use.

[Upstream installation guide](https://github.com/LogicLabs-OU/OpenArchiver/blob/v0.7.0/docs/user-guides/installation.md) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [store gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-openarchiver) uses Open Archiver’s [logo](https://github.com/LogicLabs-OU/OpenArchiver/tree/v0.7.0/packages/frontend/static/logos) and [example](https://github.com/LogicLabs-OU/OpenArchiver/tree/v0.7.0/assets/screenshots) [screenshots](https://github.com/LogicLabs-OU/OpenArchiver/tree/v0.7.0/docs/public/screenshots) from the [AGPL-3.0 project](https://github.com/LogicLabs-OU/OpenArchiver/blob/v0.7.0/LICENSE).
