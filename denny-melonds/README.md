# melonDS on Umbrel

A dual-screen emulator for playing Nintendo DS homebrew

## Start with homebrew

Use Umbrel login and HTTPS. Copy only authorized files into Downloads/melonDS and open /exchange with Ctrl+O. Direct boot is the intended mode. The package does not provide any commercial games, firmware dumps or keys. DSi firmware boot is outside this integration. No host devices are attached. The emulator exposes its mapping editor but browser gamepad forwarding is disabled. Choose Switch to Keyboard mappings for browser play.

## Controls and storage

Use Config for keyboard mapping and View to arrange screens. Click the lower display for touch input. Shift+F1 writes the first save state and F1 restores it. Avoid changing these while another session is active. The streamed desktop is shared, not isolated per user.

The app has write access to Downloads/melonDS because saves and states can sit next to the file. Use copies. Back up this directory and the private data/config profile while stopped. Restore with original ownership, UID/GID 1000. Save states may not work with later versions.
