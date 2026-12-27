# calrs on Umbrel

A booking page that shows guests when you’re free

[calrs 2.0.2](https://github.com/olivierlambert/calrs/releases/tag/v2.0.2) is in **Files & Productivity** for AMD64 and ARM64.

## Take your first booking

1. Open calrs from Umbrel over HTTPS, usually at `https://umbrel.local:18965`. Follow Umbrel's instructions to trust its certificate on each device. Leave **Require Umbrel login** on.
2. Register with your email and a new password. The first calrs account becomes the administrator. If you are the only host, turn off further registration in **Admin panel → Sign-in and security**. Guests do not need accounts.
3. Set your username, time zone and regular hours under **Profile and settings**. Under **Event types**, create a public meeting. Check the duration, availability, location, notice period and whether requests need approval. Later changes to your default hours do not update existing event types.
4. Copy the booking link and open it in a private window. A profile such as `/u/alex` lists public meetings. A link such as `/u/alex/review` goes straight to the time picker. Book a test slot and check **Bookings** in your dashboard.
5. A confirmed booking offers an **Add to calendar** download without email. For invitations, reminders and email action links, configure **Admin panel → Email and SMS → SMTP** and send a test message.

## Connect a calendar

You can start taking bookings without another calendar. To avoid conflicts with events elsewhere, add a source, run a sync and check which calendars count as busy. Separately select the writable destination for confirmed meetings.

- For [CalDAV](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/caldav.md) or [Exchange](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/exchange.md) on your LAN, allow only the calendar server's exact hostname or IP under **Admin panel → System**. Use an address the container can resolve and a certificate it trusts. The package does not grant blanket access to private calendar hosts.
- [Google Calendar](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/google-calendar.md) and [Microsoft 365 / Outlook](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/microsoft-calendar.md) require provider credentials and an accepted callback URL. Configure these under **Sign-in and security** before connecting a source. The provider may require a public domain.

## Share links safely

Anyone who can reach the app can view public profiles and book public meetings. Use private events and limited invitations for restricted appointments. Keep email action links confidential. They can authorize cancellation, rescheduling, approval or other changes without a separate login.

The local address works for devices on your network that can resolve the hostname and trust Umbrel's certificate. This package creates no internet endpoint. For remote guests, first secure your administrator account and close registration. Configure an HTTPS address that routes through Umbrel's app proxy. In Umbrel app settings, change `CALRS_BASE_URL` to that exact origin, for example `https://meet.example.org`, with no path or trailing slash. Changing the setting alone does not provide remote access. Update any registered callbacks and share the new links.

Umbrel protects registration, sign-in, the dashboard, API, MCP and OAuth routes. Only the [guest paths](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/deployment.md#which-paths-to-expose), booking actions and their resources bypass Umbrel sign-in. API and MCP clients that cannot handle Umbrel sign-in cannot connect directly. Keep the web container behind the proxy.

## Back up and restore

Stop calrs. Save the entire `data/calrs` directory in one protected backup, including `calrs.db`, any SQLite sidecar files, `secret.key` and uploads. The key is required to read encrypted credentials. Restore the directory from the same snapshot with calrs stopped and preserve ownership by UID and GID 1000. Start calrs, check an existing booking and test a calendar sync.

The [official image](https://github.com/olivierlambert/calrs/pkgs/container/calrs) runs with a read-only root filesystem and no extra published ports. Only the Umbrel proxy and calrs share the app's network. Outbound access supports calendar sync, mail and optional integrations.

[Source](https://github.com/olivierlambert/calrs/tree/v2.0.2) · [Deployment guide](https://github.com/olivierlambert/calrs/blob/v2.0.2/docs/src/deployment.md) · [License](LICENSE) · [Attribution](NOTICE)
