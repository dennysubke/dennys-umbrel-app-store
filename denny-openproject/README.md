# OpenProject on Umbrel

A project planner with task boards, Gantt charts and time tracking

## First sign-in

1. Install **OpenProject** from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Allow a few minutes to initialize the database. OpenProject lists a four-core CPU, 4 GB RAM and 20 GB free disk space in its [system requirements](https://www.openproject.org/docs/installation-and-operations/system-requirements/). Leave room for your other apps.
2. Trust the Umbrel LAN certificate and launch the app from your dashboard, typically at `https://umbrel.local:8965`. Use the hostname on the certificate. A bare IP address can fail OpenProject’s hostname check.
3. Sign in as **admin** with the password shown in Umbrel’s app settings. Enter the same password in **Current password** and set a new one. Save it in your password manager. The value in Umbrel is only for setup and stays unchanged.
4. Set your actual email address under **My account**. Configure outgoing email in **Administration** and send a test message before using email invitations or password recovery.
5. Explore **Demo project** for the schedule or **Scrum project** for boards. Create a private project when you are ready to start work. This package runs Community Edition. Optional Enterprise add-ons require a separate subscription.

## Accounts and access

Umbrel login covers the web interface, WebSockets and API. Self-registration is disabled. Create team members in OpenProject and assign them roles on the projects they need. Keep your Umbrel password private. For independent team access, first verify your administrator email and password, review project permissions and restrict network access to trusted users. You can then turn off **Require Umbrel login** for this app. OpenProject still requires its own login.

The app uses the Umbrel LAN hostname and port by default. For a custom HTTPS domain, forward WebSocket upgrades and the original Host header. Set both options in the app settings, replacing the example domain.

| Setting | Example |
| --- | --- |
| `OPENPROJECT_HOST__NAME` | `projects.example.org` |
| `OPENPROJECT_COLLABORATIVE__EDITING__HOCUSPOCUS__URL` | `wss://projects.example.org/hocuspocus` |

Include a nonstandard port in both values. Clear both overrides to return to the LAN address. External clients need to pass any additional login at the gateway.

## Storage and recovery

The [OpenProject 18.0.2](https://www.openproject.org/docs/release-notes/18-0-2/) web service and background worker share uploaded files in `data/assets`. PostgreSQL 18 stores its cluster under `data/postgres`. Database initialization and migrations finish before web and worker startup. Memcached holds temporary data. Caddy routes the web interface and the Hocuspocus WebSocket endpoint behind Umbrel’s HTTPS gateway. No container publishes a host port or uses the Docker socket.

Use Umbrel backups and retain your recovery information securely. For a manual backup, stop the app and copy the entire `data` directory with permissions and ownership intact. The database password, Rails key and collaboration secret depend on the Umbrel seed. A copy of the data directory alone is insufficient on a new installation with a different seed. Restore both directories together with the app stopped and the same secrets and PostgreSQL major version. Start OpenProject and check a project and an attachment.

[User guide](https://www.openproject.org/docs/user-guide/) · [Source code](https://github.com/opf/openproject) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
