# openleaf on Umbrel

[openleaf 0.12.0](https://github.com/AashishRichhariya/openleaf/releases/tag/v0.12.0) is a beta notepad by Aashish Richhariya. This community package runs the unmodified editor and keeps notes on your Umbrel. Your notes are separate from the public openleaf site.

## Start a note

1. Install **openleaf** and keep **Require Umbrel login** enabled. Allow several minutes for the first installation, especially on a Raspberry Pi. It downloads the pinned source from GitHub, packages from npm and the fonts used by Next.js. Later starts reuse the prepared app.
2. Open it from the dashboard using your Umbrel HTTPS address. On the default hostname, use [https://umbrel.local:28408](https://umbrel.local:28408). Trust your Umbrel local certificate on each device.
3. Start typing. The app saves shortly after you pause. **Bookmark the whole address** to return to the note. Opening the dashboard shortcut or clicking the openleaf logo starts a new page. There is no index of your notes.
4. To choose a name yourself, append it to the local address, for example [https://umbrel.local:28408/weekend](https://umbrel.local:28408/weekend). The help page displays the original website in its example, but its address form opens the name on your current host. Use the actual address in your browser when you bookmark or share a note.

Type `/` to see the formatting menu. Try `/3x4` for a table, `[]` followed by a space for a checkbox or `#` followed by a space for a heading. Use **Save as PDF** or press Ctrl/Cmd+P and choose the PDF destination in the print dialog.

## Access and backups

Anyone who can open the app and knows or guesses a note's address can read and change it. There are no individual accounts, read-only sharing controls or per-note passwords. Keep the Umbrel login requirement on and avoid confidential material. Share a PDF if others only need to read a copy. The app logs page names, so keep personal details out of addresses as well.

The database lives in `data/documents`. Use Umbrel backups or stop the app before copying that entire folder. Save a separate copy of important text. The generated editor in `data/cache` is excluded from backups. A restore, a change of CPU architecture or a package update may require the initial downloads again.

## How this package runs

Both services use the same official Node.js 26.13.1 image pinned by digest for Linux AMD64 and ARM64. The short-lived installer checks the archive of [the upstream commit](https://github.com/AashishRichhariya/openleaf/tree/e958e53e4cc43b04459395ece2bf2725df8b33a8) against its SHA-256 digest. It uses npm and pnpm lockfiles with dependency scripts disabled, limits build concurrency and keeps the standalone Next.js output. It cannot access notes. If setup is interrupted, check the app logs and network connection before starting again.

The web service runs as UID 1000 on an internal network. Only Umbrel's gateway serves the editor. [Dynalite](https://github.com/architect/dynalite) listens inside that container on loopback and stores documents in LevelDB. The upstream table helper supplies local settings and creates the table when needed. No AWS credentials, public database port, host socket, external analytics or separate database app are required.

[Source and AGPL-3.0-only license](https://github.com/AashishRichhariya/openleaf/tree/v0.12.0) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Trademarks](TRADEMARKS.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The openleaf name and logo belong to Aashish Richhariya. This independent listing identifies the original software and does not imply endorsement.
