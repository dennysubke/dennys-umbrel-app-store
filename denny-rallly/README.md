# Rallly on Umbrel

A scheduling tool for finding a date through group polls

Organizers sign in by email to create and manage polls. Set up outgoing mail before the first sign-in. People invited to vote can participate as guests.

## Email and administration

In **Umbrel → Rallly → App settings → Advanced**, set `SMTP_HOST`, `SMTP_PORT` and `SUPPORT_EMAIL` to your provider's server, port and a verified sender address. Add `SMTP_USER` and `SMTP_PWD` together if the relay requires credentials. Port 587 uses STARTTLS with `SMTP_SECURE=false`. Port 465 uses implicit TLS with `SMTP_SECURE=true`. Set `NOREPLY_EMAIL` if you want a separate sender.

Set `INITIAL_ADMIN_EMAIL` to your own mailbox, save the settings and let Umbrel restart Rallly. Open `/login` on your Rallly address, enter that email and the six-digit code Rallly sends you. Complete your profile, visit `/control-panel` and claim the administrator role. Email sign-in and notifications need a working SMTP provider.

The Personal tier covers one registered account. Guest voters do not count toward the user limit. See [Rallly's self-hosting license tiers](https://support.rallly.co/self-hosting/licensing) for multi-user instances.

## Create your first poll

Open Rallly from the Umbrel dashboard and sign in. Choose **New poll**, give it a title and select possible dates or times. After creation, copy the **Invite link** and send it to the group. Participants mark their availability. Open the poll as its organizer to compare responses and finalize the date.

## Invite people outside your home network

The default invitation uses the Umbrel HTTPS hostname and port 8873. Guests on the LAN need to trust the Umbrel local certificate authority. To invite people over the internet, route your public HTTPS hostname to this app's Umbrel gateway, set `NEXT_PUBLIC_BASE_URL` to the public origin (for example `https://polls.example.org`) and apply the settings before sharing links. Open that same origin when signing in or creating polls.

## Backups

Umbrel app data holds the PostgreSQL database (`data/postgres`) and both parts of the Garage object store (`data/garage/meta` and `data/garage/objects`). For a manual filesystem backup, stop Rallly and copy the complete app data together. Restore with the original Umbrel recovery material so the session and service secrets can be derived again.

[Rallly documentation](https://support.rallly.co/self-hosting) · [Rallly 4.17.2](https://github.com/lukevella/rallly/releases/tag/v4.17.2)
