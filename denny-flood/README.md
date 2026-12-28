# Flood on Umbrel

A web dashboard for managing your torrent client

Register the first administrator and select your existing torrent client. For Transmission, provide its full RPC URL including /transmission/rpc and the client credentials. Use an authenticated API reachable from the container, not localhost. Leave Umbrel authentication enabled.

Client paths are not local Flood paths. Direct file browsing is restricted to the private /files directory, so features requiring local access to remote downloads are unavailable. Use the client to manage its files.

Stop Flood before backing up data/state and data/files. Protect the backup because it contains client credentials and signing material. Back up downloads on the client separately.
