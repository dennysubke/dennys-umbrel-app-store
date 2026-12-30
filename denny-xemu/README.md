# xemu on Umbrel

An original Xbox emulator with a browser-based desktop

## Before booting

Sign in over Umbrel HTTPS. Use Files to place your own compatible MCPX boot ROM, flash ROM, writable Xbox hard disk image and authorized disc images in Downloads/xemu. In Settings → System choose the three machine files under `/exchange`. Keep the default memory unless your software needs a different value. Close the emulator to save, then restart the app. Follow the [xemu documentation](https://xemu.app/docs/) for file requirements. Nothing is downloaded or bundled for you.

## Limits and access

This is the software-rendered desktop, not a promise of playable speed. No direct GPU, USB or gamepad forwarding. Configure controls in Input. All authorized users share the same session and can modify the dedicated exchange directory, including the disk. Keep Umbrel login enabled, never expose the internal port and do not use irreplaceable originals. Back up `data/config` and `Downloads/xemu` together while stopped.

## Version

LinuxServer.io release v0.8.134-ls101 contains build 0.8.141-8-gaebf21894f, not the version in the image tag. The manifest tracks the binary. On ARM64 the image leaves root-owned application directories at mode 0700. The entrypoint applies the AMD64 directory mode (0755) only to these directories under /opt/xemu, not to files or user data. Setup and persistence can be tested without console firmware; boot and gameplay need your own files.
