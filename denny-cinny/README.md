# Cinny on Umbrel

A Matrix chat client for rooms and direct messages

## Sign in

Open Cinny from the Umbrel dashboard over trusted HTTPS. The upstream server picker starts with matrix.org and may contact it during discovery. Enter your own Matrix homeserver before supplying credentials. Check the server address carefully. It must support HTTPS and browser access. Use an existing account to join rooms or create a private one.

## Data and recovery

Umbrel login protects the web interface, not the Matrix server. Cinny is a web client only. Messages and account data are on your chosen homeserver. Local session state and encryption keys live in the browser, not in an Umbrel volume. Verify new devices and store your Matrix recovery key safely before logging out, changing origins or removing browser data. Sign out on shared devices. Calling, single sign-on, registration and federation depend on server configuration.

## Source

[Cinny](https://github.com/cinnyapp/cinny) is licensed under AGPL-3.0. This package serves the unmodified upstream web client using the official Docker image. See the [release source](https://github.com/cinnyapp/cinny/tree/v5.0.3).
