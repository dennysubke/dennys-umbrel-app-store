# Harbor on Umbrel

[Harbor](https://getharbor.fyi) brings customer conversations, a product catalog and orders into one shared inbox. This package runs the shop inbox by Adarsha Acharya at [commit 1393ffd](https://github.com/adarshaacharya/harbor/tree/1393ffd0a50b726512605a10b58b0026a4fc1fdb). Harbor is in early development and currently ships commits without versioned releases.

## First launch

1. Install Harbor and allow a few minutes for PostgreSQL and the initial migrations.
2. In Umbrel, open **Harbor → Settings**, enter your own email address in **OWNER_EMAIL** and save. Wait for Harbor to restart. Keep the Umbrel login enabled.
3. Launch Harbor from your dashboard over HTTPS. On a default Umbrel this is [https://umbrel.local:18954](https://umbrel.local:18954). Use the hostname on your Umbrel certificate. Select **Get started**, enter the same email address and create a unique password of at least ten characters.
4. Name your shop, choose the currency and time zone and enter your delivery and payment terms. Leave the website field blank if you do not want Harbor to read a public shop website.
5. Connect an AI provider for writing and photo recognition. Add products, configure a channel and check your settings before going live. Start with **Drafts** so a person reviews messages before they reach customers. Use the test chat to check prices and policies.

If you see **Open your setup link**, save a valid **OWNER_EMAIL** in Umbrel and reopen the app after the restart. This package suppresses informational logs, including setup links. Without the address, the owner form stays locked. Once the first account exists, public sign-up is closed. Changing the setting later does not replace the owner or reset a password.

## Models and email

The setup wizard requires working writing and photo models. A gateway key such as OpenRouter can cover both. Under **My own keys**, you can choose providers separately. A local text model alone does not satisfy the photo step. Harbor includes no AI credentials, model or credit. External providers can receive customer messages, images and shop data. Review their terms and set a spending limit before enabling automated replies.

For invitations and password resets, set **SMTP_URL** and **EMAIL_FROM** together after creating the owner account. Use a URL such as `smtps://user:password@smtp.example.org:465`, percent-encode special characters in the login and use a sender address authorized by your provider. Keep these settings private. The shop’s customer email channel has separate credentials in Harbor. **AI_LOG_DAYS** controls AI trace retention and defaults to 14 days.

## Customer access

The Umbrel login protects the whole app, including the widget, uploads and callbacks. Internet visitors and external services cannot reach these routes by default. Local testing behind the login is suitable for trying the inbox.

For public use, finish owner setup first. Configure a dedicated HTTPS domain, a trusted reverse proxy with WebSocket support and the exact external origin in **PUBLIC_URL**. Both web and worker use this URL. A URL setting alone does not publish the app. Preserve the host and HTTPS scheme and overwrite forwarded client headers at your proxy.

Review the [channel requirements](https://docs.getharbor.fyi/channels/overview/) and restrict external access to the routes your integration needs. If you disable Umbrel authentication for this app, every reachable interface relies on Harbor’s own access controls. Public routes can then include product files, widgets, invoices and shared links. Protect administration routes, keep public registration closed and test access from a signed-out browser. Never expose the dashboard, database or sandbox. To return to private use, restore Umbrel authentication, remove external routing and clear the URL override.

## Storage and isolation

- PostgreSQL 17 with pgvector keeps accounts, conversations, encrypted integration credentials, orders and queued jobs under `data/postgres`. The app and worker share `data/uploads` for files and photos.
- Back up both directories together with Umbrel’s recovery material before updating or moving the app. The database, session, encryption and sandbox secrets derive separately from your Umbrel seed. A different seed can leave saved keys unreadable.
- The web server applies migrations before the worker starts. Only the proxy joins Umbrel’s main network. Database traffic and the file runner use separate internal networks. No host ports or Docker socket are mounted by the services.
- The file runner creates spreadsheets, PDFs and charts in temporary storage. It receives only its own service token, has a read-only root filesystem and runs each session under an unprivileged user. Its capabilities are limited to those the upstream runner needs to manage session users, files and processes. It has no direct internet route. Unsaved session files disappear on restart.

[Source and image builds](https://github.com/dennysubke/harbor-umbrel) · [Quick start](https://docs.getharbor.fyi/start/quick-start/) · [AI models and costs](https://docs.getharbor.fyi/team/ai-models/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
