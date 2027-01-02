# Made & Paid on Umbrel

An invoicing and bookkeeping app for freelancers and small teams

## First start

1. Open **Made & Paid** from the Umbrel dashboard. Use HTTPS on port 8518 and trust the certificate from your own Umbrel. Allow time for database setup on the first start.
2. Keep **Require Umbrel login** enabled. Create the first owner account immediately with a company name, country, email and a unique password. There are no default credentials. The country is permanent and controls the regional settings for this company.
3. Invite other team members from within the app. Each person using the private workspace also needs access through Umbrel. Use the dashboard to review outstanding amounts, create an estimate and convert it into an invoice once approved.

## Documents, email and integrations

Download PDFs locally. Configure company SMTP inside Made & Paid for sending documents. With a local address, customers receive PDF attachments. To enable invitations by email and password resets, enter the system settings in Umbrel. Use an SMTP URL such as `smtp://user:password@smtp.example.org:587` with URL-encoded credentials and an authorized sender address. Without system mail, keep your password safe and share invitation links privately.

Leave **APP_URL** empty for local use. An optional custom origin such as `https://billing.example.org` must already route to this app through the Umbrel gateway. Entering a URL does not publish the app. Changing it disconnects existing assistants. A local address cannot be opened by customers outside your network.

Private pages, setup, health checks, consent and approval screens require the Umbrel login by default. Static assets, shared invoices and estimates, the token API and the MCP protocol endpoints have exceptions. Anyone with network access and a document link can read that document. Treat links as confidential. API access requires a scoped token. Connect a trusted MCP client under **Settings → AI assistants** and review the permissions. The client must trust the server certificate. A connected provider may receive business data.

## Storage and recovery

The original multi-architecture images run the web app, worker, scheduler, migrations, PostgreSQL 18, RustFS and Gotenberg. The app creates its bucket and applies migrations on startup. Only the Umbrel gateway serves the UI. No database or object storage ports are published.

Stop the app before taking a manual backup. Keep `data/postgres` and `data/objects` together from the same point in time. Keep a separate, secure backup of the original Umbrel recovery information. The application encryption key and service passwords are derived from Umbrel secrets and this app ID. A copy of the data directories alone is insufficient on a new installation with different secrets. Restore the complete backup with the same app ID, secrets and compatible image versions. Verify sign-in, an invoice and its attachment before resuming work.

This community package is maintained independently. [Upstream source](https://github.com/nezdemkovski/made-and-paid/tree/v1.0.6) · [Release notes](https://github.com/nezdemkovski/made-and-paid/releases/tag/v1.0.6) · [Original Umbrel submission](https://github.com/getumbrel/umbrel-apps/pull/6842) · [Attribution](NOTICE)
