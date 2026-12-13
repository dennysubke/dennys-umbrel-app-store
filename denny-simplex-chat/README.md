# SimpleX Chat on Umbrel

A private messenger that works without a phone number

Run the [official Linux desktop client](https://github.com/simplex-chat/simplex-chat/releases/tag/v7.1.7) on your Umbrel. Your browser displays the desktop over an authenticated HTTPS connection. SimpleX encrypts and decrypts messages on the Umbrel, so treat it like a computer where you are signed in to your chats.

## Start a conversation

1. Install **SimpleX Chat** from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). The first installation downloads the desktop image and about 250 MiB from GitHub. Give it a few minutes.
2. Keep **Require Umbrel login** on. Follow [Umbrel’s HTTPS setup](https://umbrel.com/support/basics/accessing-your-umbrel-over-https) and open the app from the dashboard, typically at `https://umbrel.local:8964`. Use a current desktop browser. Every authorized browser controls the same session. Closing the tab leaves the client running.
3. Choose **Create your profile**, pick a display name and set a database passphrase. Save it separately. You will need it after a restart. **Use random passphrase** stores the generated value in the desktop settings in a readable form. Review the network choices and terms.
4. Create a one-time invitation and share the link privately or let your contact scan the QR code. To use a link from another device, use the clipboard panel in the desktop sidebar. Automatic clipboard synchronization is off.

The client works independently of the SimpleX servers in the official Umbrel store. The default network works without port forwarding. If you already operate routers, you can configure their addresses in SimpleX. No server credentials are imported automatically.

## Files and devices

In Umbrel Files, place an attachment in **Downloads → SimpleX Chat**. In the client, select **Downloads** (`/config/Downloads`) to attach it. Save a received file there to retrieve it from Umbrel Files. Change this folder in the app’s Umbrel settings. Other apps with access to that folder can also read its contents. Keep private backups elsewhere.

A profile created here is independent of your phone. The desktop's **Link a mobile** option needs local network connectivity that Docker's isolated network may prevent. This package targets messaging with a local desktop profile. It does not forward the browser's camera or microphone. Use the native apps for calling.

## Storage and recovery

To move an existing profile, follow the [migration instructions](https://simplex.chat/docs/guide/managing-data.html#migrate-to-another-device). Never run copies of one database on two devices. That can prevent the client from decrypting new messages.

Stop the app before a manual backup. Copy all of `data/config`, including hidden folders. It contains desktop settings, both SimpleX databases and private attachments. Protect the backup and retain the passphrase. Restore the entire directory while stopped, preserving file ownership (UID and GID 1000). Back up exported files in the exchange folder separately.

The unprivileged setup container verifies the AMD64 or ARM64 Debian package against its pinned SHA-256 digest before extraction. It can only write the disposable installation under `data/runtime`. The client mounts that directory read-only and runs as UID 1000 in [LinuxServer’s Selkies desktop](https://github.com/linuxserver/docker-baseimage-selkies). Only the Umbrel proxy connects to the desktop network. Leave internal ports 3000 and 3001 unpublished.

[SimpleX data and migration guide](https://simplex.chat/docs/guide/managing-data.html) · [Source code](https://github.com/simplex-chat/simplex-chat) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
