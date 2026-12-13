# Hypersomnia 4.5.0 for Umbrel

The installer fetches the matching Linux server and the shared WebAssembly client by commit and checks each SHA-256 digest. These files are separate from the store catalog.

## Corresponding source

Download this branch as a ZIP or clone it with `git clone --depth 1 --single-branch -b assets/hypersomnia-4.5.0 https://github.com/dennysubke/dennys-umbrel-app-store.git hypersomnia-files`. From its root, run `bash source/get-source.sh server` and `bash source/get-source.sh web`. Each command retrieves the [exact upstream source](https://github.com/TeamHypersomnia/Hypersomnia/tree/6388105856a7d93d1b322f137c3a8a65bea76277) and its submodules, applies the corresponding modified files and verifies every source file from the original build.

[Build instructions, launcher, patches and browser integration](https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-hypersomnia) are included with the app. Each source directory contains the original build metadata. The web toolchain directory includes the generated version, submodule list and asset verification report. See LICENSE.md for the game license and asset attribution.
