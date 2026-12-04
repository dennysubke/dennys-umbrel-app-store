# Grimmory on Umbrel

A home library for ebooks, comics and audiobooks

Open Grimmory from the Umbrel dashboard, trust Umbrel’s local HTTPS certificate if prompted, and create your administrator account. Create additional accounts in Grimmory for other readers. They can open `/login` on your Grimmory address and use their own credentials.

## Add books

1. In **Umbrel Files → Downloads → Grimmory → Books**, copy the ebooks, audiobooks or comics you want to index.
2. In Grimmory, create a library, select **/books** and start the scan. Turn on folder monitoring if you want Grimmory to pick up later changes.
3. For imports that you want to review first, place the files in **Downloads → Grimmory → BookDrop**. Review the pending items in Grimmory, choose a destination library and confirm the import.

You can change either folder under **Grimmory → Settings → Folder access** in Umbrel. Choose separate folders for the library and BookDrop. Grimmory has write access to both. Use a copy when trying its file organization options on an existing collection.

## Readers and backups

Use the OPDS, Kobo or KOReader settings in Grimmory to configure a compatible device. For the local HTTPS address, the device must trust your Umbrel certificate. Use a trusted HTTPS domain if your reader cannot install the local certificate.

Grimmory stores the catalog, accounts and reading progress in its MariaDB database. The database and app files are in the app data directory. For a manual backup, stop Grimmory and copy its app data together with the Books and BookDrop folders. This installation uses its own database and port 6067, so it can run alongside BookLore.

[Grimmory source](https://github.com/grimmory-tools/grimmory) · [Reader guides](https://grimmory.org/docs/) · [Release 3.5.1](https://github.com/grimmory-tools/grimmory/releases/tag/v3.5.1)
