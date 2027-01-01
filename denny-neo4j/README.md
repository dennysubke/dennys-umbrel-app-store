# Neo4j Community on Umbrel

A graph database with an interactive Cypher workspace

Trust your Umbrel certificate, then open the app in a desktop browser. Sign in to Umbrel and connect as neo4j with the initial password from the app details. Use bolt+s with the exact app hostname and port, not localhost:7687. Keep track of any password changes.

The internal gateway routes Browser requests and Bolt WebSocket traffic through one authenticated endpoint. Raw Bolt clients and cluster features are not included. Stop the app before backing up its data directory. Logs are ephemeral.

The Java heap is limited to 512 MiB and the page cache to 256 MiB. Allow additional memory for the database and operating system.
