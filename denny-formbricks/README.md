# Formbricks on Umbrel

A survey builder for collecting feedback and analyzing responses

## Create your first survey

1. Open Formbricks from Umbrel. Use the local HTTPS address shown by your device, normally `https://umbrel.local:18275`. Trust your Umbrel's local certificate on the devices you will use.
2. Allow several minutes for the initial download and database migrations. Keep **Require Umbrel login** enabled. Click **Get started**, create the first administrator with your own email address and save the password in a password manager.
3. Sign in to Formbricks and create an organization. You can skip the invitation step. Choose **Start from scratch** or a template, enter the questions and preview the survey.
4. Activate the survey. Use **Distribute** to copy the survey link. Open it in a separate browser window, submit a test answer and check **Responses** and **Summary**.

## Sharing and privacy

The setup screens, dashboard, sign-in and management API sit behind Umbrel login. Each administrator also signs in to Formbricks. Respondents can open shared links from devices that can reach the app and trust the local certificate. They do not need your Umbrel credentials. Anyone with a valid, unrestricted survey link can respond. Treat links and public survey media accordingly.

The proxy allows the survey pages and client API, renderer assets, Formbricks storage routes and the signed upload form. Formbricks authorizes private downloads and deletes. The local object store accepts presigned browser uploads through a single POST endpoint. Its own console and API ports are not published.

The default URL is local to your network. This package does not configure a public domain, DNS, a tunnel or router forwarding. If you already operate a trusted HTTPS reverse proxy, set `WEBAPP_URL` and `BETTER_AUTH_URL` to the same external origin without a trailing slash. Preserve the Host header, use that address for sign-in and test a share link separately. Keep the administrative routes protected. Do not expose PostgreSQL, Valkey, Hub, Cube, SpiceDB or RustFS.

## Optional email

Email verification and password recovery start disabled. In the app settings on Umbrel, enter `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `MAIL_FROM`. Use a dedicated SMTP password and a verified sender. Set `SMTP_PORT` to `587` for STARTTLS or `465` for implicit TLS. You can also set `MAIL_FROM_NAME`. Save your changes and test delivery before setting `PASSWORD_RESET_DISABLED` or `EMAIL_VERIFICATION_DISABLED` to `0`. People following email links still need access to the configured HTTPS address.

Formbricks telemetry is disabled. The app can check a password hash prefix with Have I Been Pwned when you set a password. Set `PASSWORD_HIBP_CHECK_DISABLED` to `1` to skip that request. External integrations, webhooks and email can send data to services you configure. Some advanced features require a Formbricks license.

## Storage and recovery

| Location | Contents |
| --- | --- |
| `data/postgres` | Surveys, responses, users, Hub jobs and the separate SpiceDB database |
| `data/objects` | Uploaded images, attachments and object storage metadata |
| `data/valkey` | Persistent Valkey state |

Back up the complete app and keep your Umbrel recovery information private. A manual backup requires stopping Formbricks and copying all three directories together with their ownership and permissions. Database passwords, file credentials, authentication and encryption keys are derived separately from Umbrel's secrets. Restoring the folders with different secrets can prevent access to the data. Use local storage that supports Linux permissions and database locking.

## Package details

The package targets native AMD64 and ARM64 installations of umbrelOS 2.0 with local HTTPS. It includes all required services. Allow sufficient memory and disk space for the web application, background jobs, database and analytics. The initial download and first start are larger than those of a single-container form editor.

The package follows the [Formbricks Docker deployment](https://github.com/formbricks/formbricks/tree/6.2.11/docker). The Cube configuration, feedback model and RustFS initialization script are unmodified files from that release. Their upstream license is included in [hooks/LICENSE](hooks/LICENSE). Local SMTP, third-party accounts and external AI services are optional. No enterprise license is bundled.

The [installation test](../.github/workflows/formbricks.yml) uses a disposable Umbrel host for each architecture. It checks owner setup, publishing, access without a dashboard session, signed uploads, private file access and survival of survey responses and files across an app restart.
