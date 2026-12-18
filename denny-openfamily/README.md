# OpenFamily on Umbrel

Keep appointments, chores, recipes, groceries and the family budget together. [OpenFamily](https://openfamily.fr/) works in your browser and includes a kiosk view for a kitchen tablet. The interface supports German.

## Set up your household

1. Install **OpenFamily** from Denny’s Community Store on a trusted network. Open it from your Umbrel dashboard. The first launch initializes PostgreSQL and can take a minute.
2. Sign up with your own name, email and password. This creates a household you own. Save your password in a password manager. The default installation has no outgoing mail service for password resets.
3. In Umbrel, open **OpenFamily → Settings** and set `REGISTRATION_ENABLED` to `false`. Save the change and wait for the app to restart. Until you close registration, anyone who can reach the app can create a separate household on your server.
4. Sign back in and open **Family**. Add profiles for people who do not need a login. To share the same household with another account, send an invitation link privately and choose the appropriate role. Links work with registration closed. Set your time zone in OpenFamily if reminders arrive at the wrong time.

## Phones, calendars and integrations

Use the HTTPS address shown by Umbrel, typically `https://umbrel.local:18492`. Trust the local certificate on each device. In a supported browser you can add OpenFamily to the home screen and enable notifications. For the [Android client](https://github.com/NexaFlowFrance/OpenFamily/releases), use the same server address if the app trusts its certificate. If the client rejects the local certificate, use a reachable HTTPS address with a certificate it accepts.

OpenFamily manages its own accounts. Umbrel’s additional sign-in screen is off so mobile clients, calendar feeds and API tokens can work. Keep the service on a trusted network or VPN. Treat invitation, calendar and kiosk links as private. A display link can show family information to anyone who has it.

| Umbrel setting | How to use it |
| --- | --- |
| `REGISTRATION_ENABLED` | Starts at `true`. Choose `false` once the first account exists. |
| `APP_PUBLIC_URL` | Defaults to Umbrel’s local HTTPS address and app port. If you already have another HTTPS address, set it here so invitation links open there. Include the port if needed. This setting does not configure remote access. |
| `INTEGRATIONS_BLOCK_PRIVATE_IPS` | Starts at `true`. Set it to `false` only if you trust every user and need to connect integrations, webhooks or AI to a private address. This allows requests from OpenFamily to your local network. |

Keep WebSocket forwarding enabled on any additional reverse proxy for live updates. OpenFamily works without a cloud account or an AI service. Connecting an external provider can send data to that provider.

## Storage and recovery

The [NexaFlow image](https://github.com/NexaFlowFrance/OpenFamily/tree/v2.5.0/docker/all-in-one) runs the UI, API and PostgreSQL 16 on Linux AMD64 and ARM64. Only the Umbrel proxy connects to the web service on port 3000. The database listens on the container’s loopback interface. The entrypoint initializes permissions and then runs PostgreSQL and the application as separate unprivileged users.

The app’s `data/openfamily` folder maps to `/data`. It holds `postgres/` and `openfamily.env`, which contains the database password, session secret and push keys. Keep the entire folder on a local filesystem with Unix permissions. Protect backups as carefully as the original data.

Before an update or a manual move, stop OpenFamily and back up the entire folder with ownership and permissions intact. Restore it with the app stopped and the same PostgreSQL major version, then start the app. For a live database export, follow the [upstream backup guide](https://github.com/NexaFlowFrance/OpenFamily/blob/v2.5.0/INSTALLATION.md#the-quick-way-one-container) and use the container name `denny-openfamily_web_1`. Keep the secrets file with the dump so saved integration credentials remain readable.

[OpenFamily source and support](https://github.com/NexaFlowFrance/OpenFamily) · [Umbrel packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
