# MAME on Umbrel

A hardware emulator for exploring arcade machines and early computers

## First machine

Open over Umbrel HTTPS. Select Unfiltered on the left if Available is empty. Type `ssem` to find the Manchester Small-Scale Experimental Machine, a 1948 computer that requires no external ROM. Select the star to bookmark it, or press Enter to launch. Escape returns to the menu. Use Tab during emulation to check keyboard mappings.

## Media and access

Place authorized archives in `Downloads/MAME/roms` using Umbrel Files and restart the app. The entire `Downloads/MAME` folder maps to `/mame` read-only. Sets must match the installed version and may require additional BIOS, parent or device files. No games or commercial firmware are provided. Do not expose the internal port. All authorized users share the same session and profile. Software rendering can be slow and gamepad forwarding and GPU passthrough are disabled.

## Backup

Stop the app and back up `data/config` including `.mame` for settings, favorites, save states and NVRAM. Protect `Downloads/MAME` separately.
