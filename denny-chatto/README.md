# Chatto on Umbrel

A group chat app with rooms, threads and message search

## Start a conversation

1. Install Chatto from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust Umbrel’s local certificate and open the app from the dashboard. The usual address is `https://umbrel.local:8969`. Use the same hostname on each device.
2. Sign in as `founder` with the password under **Default credentials** in Umbrel. This local account has the owner role. Change its password in Chatto and keep the new password safe. Umbrel continues to show the original one.
3. In **Overview**, join **#general** and send a message. Start a thread for replies on one subject. Use **Search** to find messages across the rooms you can read.
4. To change the server name, manage roles or set an invitation policy, select the shield next to your profile, enable privileged mode and open **Server Admin**.

Chatto handles sign-in. Each member needs a Chatto account and access to the server address. Keep your Umbrel credentials private. The installer creates the owner before the web interface starts. The public setup wizard and self-registration are disabled.

## Add members without email

Open the Umbrel host terminal and run the following command, replacing the example login and display name. Enter a unique temporary password when prompted and ask the new member to change it after signing in.

```sh
sudo docker exec -it denny-chatto_web_1 /chatto operator user create --login river --display-name "River Lee"
```

If someone loses access, look up their user ID and use it in the second command. The new password prompt is interactive.

```sh
sudo docker exec -it denny-chatto_web_1 /chatto operator user list --search river
sudo docker exec -it denny-chatto_web_1 /chatto operator user set-password USER_ID
```

The [operator CLI](https://docs.chatto.run/guides/operations/operator-cli/) has full control of the server. Its socket stays inside the web container. Never share it with another service.

## Offer email signup

1. For a private group, first select **Server Admin → Registration → Account creation → Invite Code Required**. Create a code under **Invites**. Without this restriction, anyone who can reach the server and verify an email address can register once signup is enabled.
2. In Umbrel’s Chatto settings, enter your SMTP host, username, password and sender. Use port 587 with `mandatory` for STARTTLS or port 465 with `implicit` for SMTPS. Set `CHATTO_SMTP_ENABLED` to `true`.
3. Add and verify your own email address in Chatto to test delivery and enable password recovery. Then set `CHATTO_AUTH_DIRECT_REGISTRATION` to `true` if you want members to register. Share the server URL and any required code privately. Email signup still requires verification when using a code.

## Remote access and calls

For a public domain, configure a trusted HTTPS reverse proxy that preserves the Host header, supports WebSocket upgrades and accepts file uploads. Set `CHATTO_WEBSERVER_URL` to the exact external origin including any nonstandard port. Open Chatto on that origin. The local certificate and hostname are the defaults for LAN use.

Voice, video and screen sharing are optional. Supply a [LiveKit deployment](https://github.com/chattocorp/chatto/tree/v0.6.1/examples/dockercompose) reachable from Chatto and every caller. Configure the signed LiveKit webhook at `https://chat.example.org/webhooks/livekit` using your actual Chatto domain. Enter the secure WebSocket URL, matching API key and secret in Umbrel. Use a unique server ID when sharing a LiveKit cluster. Only then enable `CHATTO_LIVEKIT_ENABLED`. Media ports belong on the LiveKit host. This package opens no separate media ports.

## Storage and recovery

This package uses the [upstream Chatto 0.6.1 image](https://github.com/chattocorp/chatto/releases/tag/v0.6.1) on AMD64 and ARM64. One unprivileged process runs the web client, embedded NATS JetStream, file processing and message search. Its Docker network is shared only with the app proxy. The default upload limit is 25 MB per file.

For a manual backup, stop Chatto in Umbrel and copy the entire `data/chatto/server` directory. Keep `chatto.toml`, the event store, uploads and encryption keys together. Protect the backup and record any custom Umbrel settings separately. Restore the complete folder with ownership 1000:1000 while Chatto is stopped. Never copy a live JetStream directory or start two servers against the same data. For portable archives, see [Backup and Restore](https://docs.chatto.run/guides/operations/backup-restore/).

The search index contains message text. Chatto rebuilds it after each start in temporary memory shared with media processing, limited to 512 MiB. Search may take time to catch up. This configuration is intended for small groups.

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-chatto) shows example conversations. The [app icon](https://github.com/chattocorp/chatto/blob/v0.6.1/apps/frontend/static/icons/icon-512.png) and Chatto name belong to ChattoCorp GmbH. This community package is independently maintained.

[Documentation](https://docs.chatto.run/) · [Source code](https://github.com/chattocorp/chatto) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
