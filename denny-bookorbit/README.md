# BookOrbit on Umbrel

A personal library for reading ebooks, comics and audiobooks

## First launch

1. Install **BookOrbit** from Denny’s Community Store and open it from your dashboard. In the setup wizard, paste the **default password shown by Umbrel** into the setup token field. Choose your own administrator username, email and password. Use that account for subsequent sign-ins.
2. In Umbrel Files, copy books into **Downloads → BookOrbit → Books**. Create a library in BookOrbit, select `/books` and start the scan. Drop new files into **Downloads → BookOrbit → Inbox** to review them in **Library Dock** before filing them.
3. You can point either folder at another location under **BookOrbit → Settings → Folder access** in Umbrel. Choose separate locations for the library and inbox. BookOrbit can organize and write to the selected folders.

The local HTTPS address uses port **6061**. For Kobo, KOReader or OPDS, follow the integration instructions in BookOrbit and use a server certificate your device trusts. If you use your own HTTPS domain, set `APP_URL` to that address in the app’s Umbrel environment settings so generated links and callbacks use it.

## Moving from BookLore

BookOrbit has its own PostgreSQL database and book folders. You can try it while keeping BookLore and its MariaDB database available.

1. Back up BookLore and copy its book files into the new library. With this store’s BookLore package the default book directory is `app-data/denny-booklore/data/books` under the Umbrel data directory. Scan the copy in BookOrbit before editing metadata or starting an import. Create the BookOrbit accounts that should receive each reader’s progress.
2. Check the source version before importing metadata. This store’s BookLore **1.2.1** keeps filenames in `book`. BookOrbit’s importer requires a `book_file` table. For this version, restore the BookLore backup to a separate instance and upgrade that copy to a compatible BookLore release. The upstream migration guide lists **2.2.2** as tested. If you just want to read the books, the scan in step 1 is sufficient.
3. In **Settings → Maintenance → Import from Booklore**, connect the wizard to the compatible MariaDB database with a read-only account. If the restored database runs in Docker on the same Umbrel, you can attach that database container temporarily to `denny-bookorbit_library` with a unique network alias and enter that alias as the database host. Use its internal port `3306`. The optional media root is only needed for importing source cover images.
4. Map the source users and library paths to their BookOrbit counterparts. Run a dry run and review matched books, unmatched files and warnings. Start the import when the preview matches your collection. Keep the backup until you have checked a few books, highlights and reading positions. PDF annotations and some reader preferences do not transfer.

[BookOrbit migration guide](https://bookorbit.app/migration/) · [BookLore releases](https://github.com/booklore-app/booklore/releases)

## Backup

Back up the app data, both selected media folders and your Umbrel seed. The app data contains the database and BookOrbit’s covers and settings. The seed protects credentials stored for migrations and optional integrations. Stop BookOrbit before making a manual filesystem copy of the database.

[BookOrbit 3.11.0 source](https://github.com/bookorbit/bookorbit/tree/v3.11.0) · [Reader and device guides](https://bookorbit.app/) · [Community request](https://github.com/dennysubke/dennys-umbrel-app-store/issues/99)
