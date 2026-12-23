# MyBibliotheca on Umbrel

Keep a catalog of your books and a journal of your reading sessions. Each reader can have their own shelf, ratings and notes. MyBibliotheca tracks books and reading activity. You can connect an existing Audiobookshelf server for a separate media collection.

## First launch

1. Open **MyBibliotheca** from the Umbrel dashboard. The usual address is [https://umbrel.local:28416](https://umbrel.local:28416). Use your own Umbrel hostname and trust its local certificate. Keep **Require Umbrel login** enabled, especially during setup.
2. Choose a username, enter an email address and create a unique administrator password. There are no default credentials.
3. In step 2, select your time zone and give the library a name. Add your own [Google Books API key](https://docs.mybibliotheca.org/stable/google-books-api-key/) or check **I'm skipping this**. Shared lookup quotas can make searches slow. You can enter a key later under **Settings → Server → Metadata**.
4. Choose **Fresh Start** to begin with an empty shelf, then confirm. You can also [import a collection](https://docs.mybibliotheca.org/stable/importing-books/) from Goodreads, StoryGraph or CSV.
5. In **Library**, select **Add Books**. Enter a title manually or look up an ISBN. For barcode scanning, open the trusted HTTPS address and allow camera access. Online searches and cover requests send book information to external providers.
6. Select **Reading Log** to enter a session, pages, minutes and notes. Open **Stats → Reading Journey Calendar** and select a day’s book to revisit the entry.

## Storage and recovery

| App data directory | Contents |
| --- | --- |
| `data/app` | Covers, uploads, settings, session files, database selection and in-app backups |
| `data/migration_backups` | Backups made by the legacy import wizard. Setup also creates empty subdirectories here. |
| `data/postgres` | PostgreSQL 17 database with accounts, books and reading history |

Use the [in-app backup tools](https://docs.mybibliotheca.org/stable/backups/) and keep a copy off the device. For a full manual backup, stop MyBibliotheca in Umbrel and copy all three directories together with their ownership and permissions. Keep the Umbrel recovery information safe. The database password, session secret and password salt are derived separately from Umbrel. Restore all three directories together with the original Umbrel secrets before starting the same package version. Redis only holds disposable cache data.

Treat backups as private. They can contain personal notes, account data and settings. For older Kuzu libraries, complete the [upstream migration](https://docs.mybibliotheca.org/stable/migration/) on the original installation before transferring data. This package starts a fresh PostgreSQL installation.

## Package details

The web app runs as UID and GID 1000 with a read-only root filesystem. Only the Umbrel proxy joins the shared network. The web service has outbound access for book lookups. PostgreSQL and Redis share an internal network with it. No service publishes a host port directly. The proxy also protects API routes, so unattended clients that cannot sign in to Umbrel may be unable to connect.

All three image versions are pinned by multi-platform digest for Linux AMD64 and ARM64. The app starts with one web worker to conserve memory and initialize the schema once. After setup, increase the worker count in Umbrel's app settings for a busier library. The Redis cache has a 128 MiB limit.

The package mounts a corrected [reading calendar template](templates/reading_journey.html) read-only over the [3.0.4 file](https://github.com/pickles4evaaaa/mybibliotheca/blob/v3.0.4/app/templates/stats/reading_journey.html). It removes a stray CSS fragment and duplicate event handlers, keeps the selected session's own notes visible and restores the pattern, season and year controls. The unfinished two-year comparison is omitted. Review this override at the next upstream update. The original image and database schema are unchanged.

## Credits and support

[MyBibliotheca 3.0.4](https://github.com/pickles4evaaaa/mybibliotheca/releases/tag/v3.0.4) by pickles4evaaaa is available under the [MIT license](templates/LICENSE). The store uses the [project icon](https://mybibliotheca.org/static/pwa/icon-512.png) on a cream background and the [bookshelf artwork](https://github.com/pickles4evaaaa/mybibliotheca/blob/v3.0.4/app/static/bookshelf.webp). Screenshots show a sample library with covers from [Standard Ebooks](https://standardebooks.org/).

[Documentation](https://docs.mybibliotheca.org/stable/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/pickles4evaaaa/mybibliotheca/issues)
