# Tymeslot on Umbrel

[Tymeslot](https://tymeslot.app) lets guests choose a meeting and book an open time in their own time zone. You set the hours, duration, location and buffer between meetings. A connected calendar supplies busy times and receives bookings.

This community package runs the unmodified [Tymeslot 1.64.0 image](https://hub.docker.com/r/luka1thb/tymeslot) on Linux AMD64 and ARM64. It includes PostgreSQL. **You need a writable calendar to finish setup.** Allow about 1 GB of available memory before installing.

## First launch

1. Keep **Require Umbrel login** on. Open Tymeslot from Umbrel over HTTPS on port **28413**. Use the hostname on your Umbrel certificate, usually `https://umbrel.local:28413`. Trust the Umbrel certificate on your device if prompted by Umbrel.
2. Choose **Sign up** and use your own email address and a new password. The first account becomes administrator. Email is off by default, so this first account can log in immediately. There is no shared password.
3. Sign in and open `/admin` in the same browser. Turn off new registrations if you are the only host. Guests can book without registering for a Tymeslot account.
4. Return to `/onboarding`. Choose your name and link, connect a writable calendar, set your meeting length and hours, then choose a theme. Select **Copy link** to keep your address and open the dashboard.

## Connect a calendar

| Calendar | What to enter |
| --- | --- |
| Apple iCloud | Your Apple Account email and an app-specific password |
| Nextcloud, Radicale or another CalDAV server | A reachable CalDAV base URL, username and dedicated password. Create a writable calendar on the server first. |
| Google Calendar | Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in Umbrel and register the HTTPS callback `/auth/google/calendar/callback`. |
| Microsoft Outlook | Set `OUTLOOK_CLIENT_ID` and `OUTLOOK_CLIENT_SECRET` in Umbrel and register the HTTPS callback `/auth/outlook/calendar/callback`. |

For a **private CalDAV server**, first restrict host accounts to trusted users. In **Umbrel → Tymeslot → Settings**, enable `ALLOW_PRIVATE_IPS_FOR_CALENDAR` and wait for the restart. This permits any signed-in Tymeslot host to reach private addresses for calendar connections. Video and webhook connections retain their separate restrictions. Prefer HTTPS with a trusted certificate. A calendar URL must be reachable from the container and support CalDAV authentication directly. A browser login screen in front of the calendar blocks discovery.

For OAuth, configure an HTTPS domain accepted by the provider and register the full callback URL on that domain. Umbrel derives a separate state secret for each provider. Follow the [Google](https://tymeslot.app/docs/google-calendar) or [Microsoft](https://tymeslot.app/docs/outlook-calendar) setup guide for permissions.

## Send invitations and reminders

Until you configure email, Tymeslot discards messages, including password resets and verification links. In Umbrel app settings, enter an authorized `EMAIL_FROM_ADDRESS`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME` and `SMTP_PASSWORD`. Use port **587** for STARTTLS or **465** for implicit TLS. Select **smtp** for `EMAIL_ADAPTER`, save and send a test invitation to yourself. Anyone who can access these settings can see the credentials. Use dedicated app passwords.

## Share a booking page

By default, Umbrel protects the entire app, including booking links. To host a public booking page, first secure your administrator account, close registration under `/admin` and verify email delivery.

1. Set up a dedicated HTTPS reverse proxy for the app on port **28413**. Use a trusted upstream certificate, pass through WebSocket upgrades and replace incoming forwarded headers with values from the proxy. Keep the Umbrel dashboard and database private.
2. In Umbrel app settings, set `PHX_HOST` to the public hostname alone, such as `book.example.org`, and `URL_PORT` to the external port, normally `443`. For both public and local access, set `WS_ALLOWED_ORIGINS` to both exact origins, for example `https://book.example.org,https://umbrel.local:28413`. Substitute your actual hostnames.
3. Only when ready for guest access, turn off **Require Umbrel login** for this app. This removes the Umbrel gate from the whole app. Tymeslot still authenticates its dashboard. Keep registration closed.
4. Open your booking link in a private browser window. Check that the calendar loads, a booking arrives on the right calendar and the email links use the public address. To return to private use, re-enable Umbrel login and clear the public hostname, port and origin overrides.

## Storage and recovery

| App data | Contents |
| --- | --- |
| `data/app` | Uploads, time zone data and generated keys, including hidden files |
| `data/postgres` | Accounts, settings, encrypted connections and meetings in the embedded database |

Stop the app before a manual backup. Copy both directories together with their ownership and permissions. Restore the matching pair before starting Tymeslot. Losing the keys can make stored calendar credentials unreadable. Keep backups private and back up your connected calendars separately.

The package pins the multi-platform image by digest. Only the Umbrel app proxy reaches the application network by default. PostgreSQL listens on the container's loopback interface. The entrypoint prepares storage and drops privileges. The remaining filesystem is read-only apart from temporary mounts.

[Docker guide](https://github.com/Tymeslot/tymeslot/blob/v1.64.0/README-Docker.md) · [Administration](https://github.com/Tymeslot/tymeslot/blob/v1.64.0/docs/ADMIN.md) · [Source](https://github.com/Tymeslot/tymeslot/tree/v1.64.0) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Tymeslot is released under the [GNU AGPLv3](LICENSE). The Tymeslot name and [logo](https://github.com/Tymeslot/tymeslot/blob/v1.64.0/priv/static/images/brand/logo.svg) are [trademarks of Diletta Luna OÜ](https://github.com/Tymeslot/tymeslot/blob/v1.64.0/TRADEMARK.md). This independent community package identifies the original software and has no affiliation with its publisher.
