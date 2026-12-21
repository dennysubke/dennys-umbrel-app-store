# EventLetter on Umbrel

A shared contact list for date polls, invitations and newsletters

## First sign-in

1. Keep your Umbrel online while it builds EventLetter. The first install can take several minutes. The package includes its own PostgreSQL database and runs independently of Keila.
2. Open EventLetter from your dashboard at the HTTPS address shown by Umbrel, usually `https://umbrel.local:5103`. Trust the local Umbrel certificate and use the device hostname.
3. Sign in as `admin@eventletter.invalid` with the password under **Default credentials** in Umbrel. Read the administrator notes and continue. Open **Account → Change Password** and save the new password. Umbrel continues to show the original password. The initial address has no mailbox for password recovery. Save your recovery codes if you enable two-factor sign-in.
4. Create a project and choose the purpose of your organisation. Add a contact, open **Polls**, enter two possible dates and save a draft. You can do this before configuring mail.

## Invitations and newsletters

Add a sender **inside the project** for invitations, reminders, polls and newsletters. Use the settings from your mail provider, verify the sender address and send a test to your own mailbox first. Add members individually or import a CSV. After choosing a date, you can turn the poll into an event and track replies.

For account mail such as password resets, use **App settings** in Umbrel. Set `MAILER_SMTP_HOST`, `MAILER_SMTP_FROM_EMAIL` and `MAILER_SMTP_PASSWORD` together. The username defaults to the sender address. Set `MAILER_SMTP_USER` if it differs. Automatic TLS uses implicit TLS on port 465 and STARTTLS on other ports, including the default 587. System mail stays disabled until all three required fields are present.

## Guest access

By default, links use the local HTTPS hostname and port. EventLetter handles login itself. New user accounts require an administrator. A guest with a personal link can submit or change that person's response without an account. Keep links private and avoid recording them in proxy logs.

To reach guests outside the LAN, first set up a dedicated domain with a trusted HTTPS certificate and WebSocket forwarding to this app. Keep the Umbrel dashboard and database private. Set `EVENTLETTER_PUBLIC_HOST` to the hostname alone, such as `events.example.org`. Use that same HTTPS origin on port 443 for editing. The setting does not configure DNS, a certificate or port forwarding. Test a new invitation in a private browser off the LAN. Old messages keep their original URLs. Clear the setting to return to the LAN address.

## Storage and updates

Stop EventLetter before a manual backup. Keep `data/postgres` and `data/uploads` together with your Umbrel recovery material. Protect these backups as they contain contact details and sender settings. Restore both directories together. The administrator is created only on an empty database. Before opening public event registration, review the project privacy settings and make `BACKUP_KEEP_DAYS` match your actual retention policy. The value only changes the registration notice.

## Source and packaging

The [Dockerfile](Dockerfile.template) pins [EventLetter 0.5.6](https://github.com/TS-LU/eventletter/tree/2474af392e15166fdc1d76ea10d0ca091c5f0c8c) by commit and archive checksum. Upstream ships an AMD64 image. Umbrel builds the release natively for AMD64 or ARM64 with the upstream dependency locks. The only application code change renames the session cookie from `_keila_key` to `_eventletter_key` so both apps can use the same hostname. The source link in EventLetter points here. The runtime has a read-only root filesystem and runs as UID 1000. PostgreSQL 17 has its own internal network and a separate application role.

[EventLetter documentation](https://github.com/TS-LU/eventletter/tree/v0.5.6/docs) · [Operator notes](https://github.com/TS-LU/eventletter/blob/v0.5.6/docs/operator-duties.md) · [AGPLv3 license](https://github.com/TS-LU/eventletter/blob/v0.5.6/LICENSE.md) · [Credits and third-party notices](https://github.com/TS-LU/eventletter/blob/v0.5.6/NOTICE.md)
