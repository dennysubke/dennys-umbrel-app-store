# Plik on Umbrel

A temporary drop for files and pasted notes

## Private transfers

Open Plik from the Umbrel dashboard. Select files or use Paste text to write a note. Choose an expiration time, upload and copy the regular download link. Open it from another browser signed into the same Umbrel. Do not send the management link to recipients. Keep the Umbrel login enabled.

## Limits and storage

This browser-only package has no additional account setup. It does not expose a public download service or support external CLI access. Transfers last seven days by default, up to 30 days. Each upload accepts up to 50 files of up to 1 GB each. A link can expire sooner when one-time downloads are enabled.

Files and SQLite metadata share `data/transfers`. Keep original copies elsewhere. Stop Plik before copying its data. Expiration and uninstalling the app can remove files.

## Source

[Plik](https://github.com/root-gg/plik) is distributed under the MIT license. This community packaging uses the official multi-platform image.
