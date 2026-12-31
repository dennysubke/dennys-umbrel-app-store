# PrintBench on Umbrel

A model library and print journal for 3D printing

## Set up the library

Use the HTTPS address opened by Umbrel on its local hostname. Create the first administrator with a unique password. Keep the Umbrel login enabled. Upload models in the browser or place your own files in `Downloads/PrintBench` and add `/libraries` as a read-only library. The folder is not a backup. Do not select automatic deletion or file moves for it.

## Local operation

This package isolates the web service and its worker from external networks. Use local files, collections, previews and manual print history. Network printers, cloud connections, remote imports, email recovery and direct clients are not supported. The bundled nginx handles authorized downloads. A cookie filter gives this installation a distinct scope on the shared Umbrel hostname.

## Back up

Stop the app before copying `data` and preserve ownership, installation secrets and the original Downloads folder. Restore them together. PostgreSQL 18 uses a dedicated non-superuser for PrintBench. The web service and worker share the managed files in `data/library`.

## Source

[PrintBench v0.20.0](https://github.com/PrintBench/printbench/tree/v0.20.0) is distributed under AGPL-3.0. Logo and sample screens are from `screenshots` in that release.
