# Puter

An advanced, open-source internet operating system

Open Puter from the Umbrel dashboard to reach the desktop. On a new installation, sign in as `admin` with the password shown by Umbrel. Upgraded accounts use their existing Puter passwords.

The desktop, API and file transfers use your Umbrel's HTTPS address on port 4100. To use a LAN IP or your own reverse proxy, set `PUTER_PUBLIC_URL` in the app settings to the full browser-facing address, including any nonstandard port. For Puter's optional site and app hosting, point the hosting subdomains and their wildcards at the same gateway and cover them with your TLS certificate. [Puter self-hosting guide](https://github.com/HeyPuter/puter/blob/26.11/doc/self-hosting.md)

When upgrading the previous local installation, Puter copies the SQLite database, imports app key-value data, and copies stored files into a private object bucket. The first start can take longer and needs space for a second copy of the old data. The original database and files stay in the app data directory.
