# Clean Slate on Umbrel

A food diary for meals, exercise and protein tracking

Open the app through Umbrel and enter the generated app password in the Token field. A new database receives one profile. If you regenerate the API token in Settings, use that new token instead. Keep it private. Sign out on shared devices.

The bundled gateway keeps authentication and GraphQL on the same HTTPS port, including WebSocket subscriptions. It does not expose the Hasura console. The client uses local authentication, not Firebase. Scanning a barcode may send it to Open Food Facts.

Stop the app before copying data/postgres. Restore it with the original permissions and the same Umbrel app secrets. Do not mix data directories from different PostgreSQL major versions.
