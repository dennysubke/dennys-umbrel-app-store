# Qdrant on Umbrel

A vector database with a built-in search console

Open the dashboard through Umbrel. Use the console to create points and run queries against your local collections. Generate embeddings separately. No embedding model is bundled.

Only the authenticated app proxy can reach the isolated database from outside its private network. Do not disable Umbrel login. Telemetry, CORS and remote snapshot URL recovery are disabled. Online dataset downloads and external SDK connections are not supported. Use local snapshot uploads instead. Back up storage and snapshots with the app stopped.
