# Zulip on Umbrel

A team chat app that organizes conversations by topic

## Start a conversation

1. Install Zulip on umbrelOS 2.0 or later. Allow a few minutes on first launch for database setup. Reserve at least 2 GB of RAM and 10 GB of free storage. On systems with less than 5 GB of RAM, provide swap space. Zulip recommends 2 GB of swap.
2. Open **Zulip** from the dashboard over HTTPS. On a default installation the address is `https://umbrel.local:8958`. Use the actual LAN name shown by Umbrel on every device. Install and trust the local certificate authority provided by Umbrel.
3. Sign in as `admin@zulip.local` with the password listed under **Default credentials** in Umbrel. Choose your email visibility, change your password and edit your profile. Umbrel keeps displaying the initial password. Zulip preserves your changes on restart.
4. Rename **Umbrel** in organization settings. Open **general**, start a topic and send a message. The organization requires invitations by default. Configure email before inviting others, including through reusable links.

## Email and accounts

In the advanced app settings, configure the following values together. The example uses STARTTLS. Use your own domain and a sender approved by your SMTP provider.

| Setting | Example |
| --- | --- |
| `SETTING_ZULIP_ADMINISTRATOR` | `support@example.org` |
| `SETTING_EMAIL_HOST` | `smtp.example.org` |
| `SETTING_EMAIL_PORT` | `587` |
| `SETTING_EMAIL_USE_TLS` | `True` |
| `SETTING_EMAIL_USE_SSL` | `False` |
| `SETTING_EMAIL_HOST_USER` | `notifications@example.org` |
| `ZULIP_SMTP_PASSWORD` | App password from your SMTP provider |
| `SETTING_NOREPLY_EMAIL_ADDRESS` | `noreply@example.org` |
| `SETTING_TOKENIZED_NOREPLY_EMAIL_ADDRESS` | `noreply-{token}@example.org` |

For implicit TLS use port 465 with SSL enabled and STARTTLS disabled. Keep tokenized senders enabled if possible. If your provider only allows one sender, read [Zulip’s email guidance](https://zulip.readthedocs.io/en/stable/production/email.html) before setting `SETTING_ADD_TOKENS_TO_NOREPLY_ADDRESS` to `False`. Use a dedicated address that discards replies and keep signups restricted to invitations.

Save and restart. In the **web** container terminal, send two test messages to your own address using the following command. Treat the diagnostic output as private.

```sh
/sbin/entrypoint.sh app:managepy send_test_email you@example.org
```

Set your real sign-in email under personal settings and complete verification before relying on password recovery. The server contact and sign-in address are separate.

### Adding a member without SMTP

From the **web** container terminal, create an account in the root organization and set a temporary password at the hidden prompt. Replace both example values. Share the password privately and ask the member to change it after signing in.

```sh
/sbin/entrypoint.sh app:managepy create_user -r '' alex@example.org "Alex Morgan"
/sbin/entrypoint.sh app:managepy change_password -r '' alex@example.org
```

The second command also works for an existing account if the owner loses access without email recovery.

## Connections and storage

Zulip handles sign-in for browsers, desktop apps, mobile apps and API clients. Anyone who can reach the app can view the sign-in page. Keep it on a trusted network. The package uses the Umbrel HTTPS gateway on TCP 8958. PostgreSQL, Redis, RabbitMQ and Memcached use a separate internal network with no published ports.

For remote access, configure DNS and a trusted HTTPS proxy first. Preserve the original Host header and allow long polling and uploads. Set `SETTING_EXTERNAL_HOST` to the canonical hostname, including a nonstandard port if needed, without a scheme or path. Use that address consistently. The local dashboard URL may stop working after a hostname change. [Mobile push](https://zulip.readthedocs.io/en/stable/production/mobile-push-notifications.html) requires separate registration and is off by default.

Use Umbrel backups and keep the complete app data and your Umbrel recovery information private. Restore all directories together. The package disables the image’s separate daily SQL dump. To make a manual database dump, use the PostgreSQL 17 tools inside the database container. A database dump alone omits uploads and secrets.

| Directory | Contents |
| --- | --- |
| `data/postgres` | Organizations, users, messages and search indexes |
| `data/zulip` | Uploaded files, avatars and server secrets |
| `data/rabbitmq` | Queued background jobs |
| `data/redis` | Persistent Redis state |

Both AMD64 and ARM64 use the [official Zulip Server image](https://github.com/zulip/docker-zulip/tree/13.5-0) pinned by digest. PostgreSQL 17 uses its built-in full-text dictionaries. English word stemming can differ from Zulip’s custom PostgreSQL image.

[Zulip help](https://zulip.com/help/) · [Server source](https://github.com/zulip/zulip/tree/13.5) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
