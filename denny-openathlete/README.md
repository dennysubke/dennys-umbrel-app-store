# OpenAthlete on Umbrel

[OpenAthlete 1.14.0](https://github.com/openathleteorg/openathlete/releases/tag/v1.14.0) is a training calendar for runners, cyclists, triathletes and coaches. It runs on 64-bit Intel, AMD and ARM devices with umbrelOS 2.0 or later. Installation includes PostgreSQL 16 with pgvector and Redis 7. No other Umbrel app is required.

## Getting started

1. Install on a trusted network. Launch **OpenAthlete** immediately from Umbrel over HTTPS on port **18286**. Anyone who can reach the app before the first registration can claim that first account. Keep it off the public internet.
2. Select **Create account** and choose your own email address and password. Pick the athlete role, coach role or both. The first account is a regular OpenAthlete account. Further registrations require invitation links.
3. Plan a session in the calendar, record an activity by hand or import a FIT, GPX or TCX file. File imports work without a watch provider account or AI key.
4. To use the iOS or Android app, choose **Change server** on the login screen and enter the full HTTPS address from Umbrel, including the port, without `/api`. Your device must resolve the LAN hostname, reach the server and trust the certificate. If a client rejects your local CA, use the browser.

OpenAthlete handles its own sign-in so coaches, calendar clients and mobile apps do not need your Umbrel password. Treat a calendar subscription URL as a secret. Anyone with the link and network access can read the feed. Regenerate it in the app to revoke a shared link.

## Privacy and optional services

The database and job queue are local. When adding weather to GPS activities, OpenAthlete sends sampled coordinates and dates to Open-Meteo. Map views may load external tiles. Review these settings before importing sensitive tracks. The package supplies no analytics, email, billing or AI credentials.

An administrator can create a private `data/settings.env` under the app data directory. Use one variable per line, restrict access to the owner and stop and start the app in Umbrel after editing. The file is optional. For example, to send invitations through an existing mail server, set the following values for your provider.

```dotenv
SMTP_HOST=smtp.example.org
SMTP_PORT=587
SMTP_SECURE=false
SMTP_USER=training@example.org
SMTP_PASSWORD='replace-this-value'
EMAIL_FROM=training@example.org
```

See the [self-hosting guide](https://docs.openathlete.org/docs/getting-started/self-hosting) for provider credentials, S3-compatible image storage and alternative weather servers. To route weather to a private service, set `OPEN_METEO_BASE_URL` and, if served separately, `OPEN_METEO_ARCHIVE_BASE_URL`. Services that require a public callback cannot reach a LAN-only address. Most watch connectors need separate API access. AI features require a configured provider.

Without email delivery, a password reset link is written to the API logs. Keep logs private. An administrator can also generate a short-lived reset link on the Umbrel host using the account's actual address.

```sh
sudo docker exec denny-openathlete_api_1 openathlete reset-password runner@example.org
```

## Storage and recovery

| App data | Contents |
| --- | --- |
| `data/postgres/` | Accounts, activities, workouts, records and preferences |
| `data/redis/` | Persistent background tasks |
| `data/imports/` | Staged migration files while an import is in progress |
| `data/settings.env` | Optional administrator settings and credentials |

Stop the app before copying the entire data directory. Keep original ownership and permissions. Preserve the same Umbrel secrets and app ID when restoring. The password pepper, signing key and database credentials are derived from Umbrel's secret. A database copy alone cannot restore access on an unrelated installation. Back up any external object storage separately.

The four upstream images are pinned to multi-platform digests. Only the web service sits behind the Umbrel proxy. PostgreSQL and Redis are on an internal network. The database administrator creates the vector extension at first start, then OpenAthlete applies migrations as a separate database owner and runs the API as an unprivileged user.

The store artwork uses [the official app icon](https://github.com/openathleteorg/openathlete/tree/v1.14.0/apps/web/public/icons) and [upstream demonstration screenshots](https://github.com/openathleteorg/openathlete/tree/v1.14.0/apps/website/src/assets/screenshots) under the [project license](https://github.com/openathleteorg/openathlete/blob/v1.14.0/LICENSE).

[Upstream project](https://github.com/openathleteorg/openathlete) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
