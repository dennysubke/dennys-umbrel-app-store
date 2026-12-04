# Rallly on Umbrel

Open Rallly from your Umbrel dashboard, give your poll a title and select a few dates or times. After creation, copy the **Invite link** and send it to the group. Participants can vote as guests. If you create the poll as a guest, keep the same browser and its cookies to manage it. Use a verified account to manage polls across devices.

## Email and administration

In **Umbrel → Rallly → App settings → Advanced**, set `SMTP_HOST`, `SMTP_PORT` and `SUPPORT_EMAIL` to your provider's server, port and a verified sender address. Add `SMTP_USER` and `SMTP_PWD` together if the relay requires credentials. Port 587 uses STARTTLS with `SMTP_SECURE=false`. Port 465 uses implicit TLS with `SMTP_SECURE=true`. Set `NOREPLY_EMAIL` if you want a separate sender.

Set `INITIAL_ADMIN_EMAIL` to your own mailbox and apply the settings. Open `/login` on your Rallly address, enter that email and the six-digit code Rallly sends you. Complete your profile, visit `/control-panel` and claim the administrator role. Email sign-in and notifications need a working SMTP provider.

The Personal tier covers one registered account. Guest voters do not count toward the user limit. See [Rallly's self-hosting license tiers](https://support.rallly.co/self-hosting/licensing) for multi-user instances.

## Invite people outside your home network

The default invitation uses the Umbrel HTTPS hostname and port 8873. Guests on the LAN need to trust the Umbrel local certificate authority. To invite people over the internet, route your public HTTPS hostname to this app's Umbrel gateway, set `NEXT_PUBLIC_BASE_URL` to the public origin (for example `https://polls.example.org`) and apply the settings before sharing links. Open that same origin when signing in or creating polls.

## Backups

Umbrel app data holds the PostgreSQL database (`data/postgres`) and both parts of the Garage object store (`data/garage/meta` and `data/garage/objects`). For a manual filesystem backup, stop Rallly and copy the complete app data together. Restore with the original Umbrel recovery material so the session and service secrets can be derived again.

[Rallly documentation](https://support.rallly.co/self-hosting) · [Rallly 4.17.2](https://github.com/lukevella/rallly/releases/tag/v4.17.2)
