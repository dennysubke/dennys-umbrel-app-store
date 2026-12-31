# Fluidd on Umbrel

A browser dashboard for Klipper 3D printers

## Connect a printer

You need an existing Klipper installation and an authenticated Moonraker service. Check that the browser trusts the certificates for Umbrel and Moonraker. Configure Moonraker to accept the exact Fluidd origin, including its HTTPS scheme, hostname and port 6914. Never use a wildcard or grant anonymous access. Avoid exposing the printer to the internet.

Open Fluidd in Umbrel and choose Add Printer. Enter the HTTPS address of Moonraker, not the printer UI. Save becomes available when the WebSocket probe succeeds. Sign in to Moonraker if asked. Use only printers you control and supervise them whenever operating equipment.

## Storage and connectivity

The server delivers static files only. Your browser needs direct HTTPS and secure WebSocket access to the printer. Local printer addresses are saved in that browser. Clear site data only if you are prepared to reconnect. Back up files and configuration on the printer separately. No USB input, privileged container or printer credentials on the Umbrel host are required.

## Credits

[Fluidd v1.39.0](https://github.com/fluidd-core/fluidd/tree/v1.39.0) under GPL-3.0. Original icon from `public/img/icons`, reference views from `docs/docs/assets/images` in the same release.
