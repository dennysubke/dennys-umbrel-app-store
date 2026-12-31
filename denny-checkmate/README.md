# Checkmate on Umbrel

An uptime monitor for websites and services

## First check

Open the web container terminal in Umbrel and run `printenv SETUP_TOKEN` privately. Copy the value into the first registration form, close the terminal and create a unique administrator password. Do not share the value, screenshots or the console history. Use your Umbrel HTTPS hostname consistently. Under Uptime, add an HTTP monitor for a site you operate. Wait for the first check, then open its response-time graph.

## Limits and backup

Only monitor targets you are authorized to check. The service needs outbound connectivity to contact them. No host socket, raw packet capabilities or public ports are granted. Docker socket monitoring, privileged ping, public status pages and unauthenticated external heartbeat clients are not supported. The upstream sidebar may fetch a GitHub badge from Shields.io. MongoDB 8 needs AVX on AMD64 or ARMv8.2-A or newer on ARM64. Stop the app before backing up both MongoDB directories. Keep the Umbrel seed safe for recovery of the derived encryption key.

## Credits

Checkmate by BlueWave Labs (AGPL-3.0). The original Checkmate favicon is based on Cburnett’s chess king on [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Chess_klt45.svg), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The PNG on mint is distributed under the same license. Screens show a disposable instance checking its own HTTP routes.
