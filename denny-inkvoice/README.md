# Inkvoice on Umbrel

An invoicing app for quotes, payments and expenses

Open Inkvoice over HTTPS from Umbrel. Sign in as `admin` with the app password shown in Umbrel and change it in Inkvoice. The initial password is used only when creating the database.

Enter your business details, add a customer and create a draft invoice. Check the currency and tax rates before printing the invoice to PDF in your browser. The optional server-side PDF renderer is not included. No mail or payment provider is configured. The Umbrel login also protects customer links, webhooks and external API routes. Do not expose the container directly.

The SQLite database and attachments live under `/app/data`. Stop the app before copying the entire data directory. Keep backups private and retain your Umbrel recovery information.
