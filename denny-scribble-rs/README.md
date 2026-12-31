# Scribble.rs on Umbrel

A drawing party where friends guess the word against the clock

## Game night

Use HTTPS and sign in through Umbrel. Create a private lobby and share its URL only with people who already have authorized access. Never share Umbrel credentials. Each player needs a separate browser profile. A public lobby is listed for other authenticated players. Allow enough players per IP for the whole group because the proxy may appear as one address.

## State and network

Rooms, chat and drawings live in memory. Restarting or updating ends every game. There is no server database to back up or restore. The browser remembers sound and pen preferences. Cookies are shared across ports on the same host, so avoid simultaneous sessions on a second Scribble.rs installation there.

Only the Umbrel proxy is exposed. A non-root nginx process forwards the UI and live connections to a read-only game container and checks its HTTP health endpoint. No external game service is necessary.
