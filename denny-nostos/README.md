# Nostos on Umbrel

A personal library for reading, taking notes and writing

## From a book to a draft

1. Open Nostos from the Umbrel dashboard. The usual address is `https://umbrel.local:5099`. Trust the Umbrel certificate on each device and sign in to Umbrel if prompted.
2. Select **Add book**. Upload an EPUB or PDF, add an audiobook, or record the details of a paper book. You can also search online catalogs for free books.
3. Highlight a passage and attach a note. Use **Brain** to connect notes from different books by topic.
4. In **Studio**, type `@` and search for the author or a phrase. Select a passage to insert it with its source. Export your draft as Word, PDF or Markdown.

## Bring an existing library

In Umbrel, open **Nostos → Settings → Folder access**. Both choices are optional and give Nostos read-only access to the selected folder and its subfolders.

| Folder | What to select in Umbrel Files | Next step in Nostos |
| --- | --- | --- |
| Books and audiobooks | A folder of ebooks or audiobooks | Open **Settings → This server → External media**. Scan the folder, review the results and link the titles you want. |
| Calibre library | The library folder containing `metadata.db` and the author folders | Open **Settings → Import → Whole library → Calibre**. Review the matches and import the selected books. |

Linked media stays in its original location. Keep the folder available and rescan after adding files. You can also upload a zipped Calibre library from the Import page.

## Access and backups

Nostos SelfHosted has a single library and no separate accounts. Everyone who can open it can read, edit and delete its contents. Umbrel login covers the entire app, including the OPDS feed and book downloads. Standalone OPDS readers and external MCP clients that cannot sign in to Umbrel will not work through this proxy.

The app uses the official AMD64 and ARM64 image. It runs as UID 1000 on its own Docker network. Online catalogs and optional providers need outbound access. You can read and write without configuring an AI provider.

Keep app data on local storage for SQLite. To make a portable copy, export a `.nostos` archive and download it to another device. For a full manual backup, stop the app and copy all of `data/library`, including the database, books, local backups and the `keys` directory that protects saved provider credentials. Back up any external folders separately.

[User guide](https://docs.nostos.page/) · [Source and AGPL-3.0 license](https://github.com/Christian-Gennari/Nostos/tree/v2026.12.14) · [Release notes](https://github.com/Christian-Gennari/Nostos/releases/tag/v2026.12.14) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-nostos) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
