# Antimatter on Umbrel

A team chat server with channels, threads and video calls

## Start a team

1. Allow a few minutes for installation. Trust your Umbrel’s local HTTPS certificate on every device. Open Antimatter from the dashboard, typically at `https://umbrel.local:9004`.
2. Log in as **owner** using the password under **Default credentials** in Umbrel. This is the Antimatter system administrator. Change the password and replace `owner@antimatter.invalid` with your own address. Keep the new password safe. Umbrel continues to display the original password.
3. Choose **Create a team** and give it a name. Start a discussion in **General** or create a channel for a project. Reply in a thread to keep follow-up messages together.
4. Use the team’s invite menu to copy a link. Share it privately with people who can reach the same server address. Anyone who has a valid link can join. Revoke links when you no longer need them.

Antimatter handles sign-in for each member. You can connect compatible Mattermost clients using the same server URL if the device and client trust your certificate. Keep your Umbrel login private. The installer provisions the first administrator before the proxy accepts connections. Open registration is off. Invitations work without a mail server.

## Email and recovery

Set the SMTP host, port, encryption, credentials and sender address in the **System Console**. Send a test message before turning on email notifications and email invitations in Umbrel’s app settings. Verify delivery before relying on password recovery by email.

If you lose access, run the following in the Umbrel host terminal. Replace `owner` if you renamed the account. The command prompts for a new password.

```sh
sudo docker exec -it denny-antimatter_web_1 /antimatter/bin/amctl user change-password owner --local
```

## Calls and external access

Use a trusted HTTPS connection and allow your browser to use the microphone or camera. The bundled Calls plugin uses **18446/UDP and 18446/TCP** directly. Both ports must be reachable by callers on your LAN. The server advertises the local IPv4 address detected at startup. Choose a different address in the Umbrel app settings if you have several interfaces. Start a call from a workspace channel or direct message.

For a public domain, set up a trusted HTTPS reverse proxy that preserves the host, allows WebSocket upgrades and accepts uploads. Set `AM_SERVICESETTINGS_SITEURL` to the canonical URL such as `https://chat.example.org`. Use that address in every client. For calls across networks, plan a reachable media address or a VPN. An HTTP tunnel carries chat traffic only. If needed, set `AM_CALLS_ICE_HOST_OVERRIDE` and supply your own STUN or TURN servers as a JSON array under `AM_CALLS_ICE_SERVERS_CONFIGS`. The LAN default is an empty array.

## Storage and updates

The server runs as its own unprivileged user (UID 2000). A one-time helper with no network access sets ownership on the six Antimatter storage folders. Allow several GB of temporary disk space for the bundled plugins during startup. A private PostgreSQL 17 database stores messages and accounts. Only the application role owns the Antimatter database. The database, internal API and local administration socket have no published host ports. The setup container exits after checking the account state. Restarts preserve password changes.

For a manual backup, stop Antimatter and copy the entire app `data` folder, preserving ownership and permissions. Include PostgreSQL, configuration, uploads, plugins and the AI encryption key if present. Protect the backup and record custom Umbrel settings separately. Restore the complete set while the app is stopped. Database passwords derive from the Umbrel seed. For a move to a new seed, take a logical database dump first and restore it into the new installation with its new credentials.

This package pins the [upstream Docker build](https://github.com/AntimatterChat/antimatter-docker/tree/2179a47311a8f5ab6edb7bd9c380e35612d82507) for Linux AMD64 and ARM64. The server reports [12.0.0, build main-77](https://github.com/AntimatterChat/antimatter/tree/3c7b06aa321c9b062f62cb431b3c8d580c343b8a). It is a main-branch build. The image does not include FFmpeg for the Agents plugin’s transcription feature. The image digest fixes the exact version used by this package.

[Documentation](https://antimatter.chat/docs/) · [Source and licenses](https://github.com/AntimatterChat/antimatter) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-antimatter) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
