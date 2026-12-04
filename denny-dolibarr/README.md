# Dolibarr on Umbrel

A business suite for customers, invoices, projects and stock

Open Dolibarr from your Umbrel dashboard. The first start creates the database and can take a few minutes. Sign in as `admin` with the app password shown by Umbrel. The local HTTPS address uses port `8852`.

1. Open **Home → Setup → Company/Organization** and enter your organization, country and currency.
2. Open **Setup → Modules/Applications** and enable the tools you use. Start with **Third Parties** to add customers and suppliers. Enable proposals, orders or invoices for your sales process.
3. Create staff accounts and assign permissions under **Users & Groups**. Set up outgoing mail under **Setup → Emails** to send quotes and invoices from Dolibarr.

**Scheduled jobs.** The app checks for due jobs every five minutes. Enable or configure individual tasks under **Home → Admin tools → Scheduled jobs**. The installation assigns the scheduler key automatically.

**Backup and restore.** MariaDB stores accounts and business records in `data/mysql`. Attachments, invoice PDFs and document templates live in `data/documents`. Installed extensions live in `data/custom`. For a manual backup, stop the app and copy the whole data directory. Restore these directories together with the same Umbrel recovery information so Dolibarr keeps its database credentials and encryption key.

[Dolibarr source](https://github.com/Dolibarr/dolibarr) · [Official Docker image and configuration](https://github.com/Dolibarr/dolibarr-docker) · [User documentation](https://wiki.dolibarr.org/index.php/User_documentation)
