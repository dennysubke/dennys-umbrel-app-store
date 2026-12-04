# EspoCRM on Umbrel

A CRM for tracking customers, sales and follow-ups

Open EspoCRM from the Umbrel dashboard. Sign in as `admin` with the app password shown in Umbrel. The first launch initializes the CRM database. Under **Administration → Users**, add a separate user for each team member and assign roles. Add your first company under **Accounts** and link a **Contact** or **Opportunity** to it.

The background daemon runs scheduled jobs, including reminders and mail collection. Configure mail accounts in EspoCRM to use email features. Live notifications share the app’s HTTPS port (`8936`).

## Backups

For a manual backup, stop the app in Umbrel and copy the entire `data` directory. `mysql` contains the CRM records. `espo` contains configuration and uploaded files. `custom` and `client-custom` contain server and browser customizations. Restore all four directories together while the app is stopped. Keep your Umbrel recovery information with the backup so the installation can derive the same database credentials.

[EspoCRM user guide](https://docs.espocrm.com/) · [Upstream Docker installation and upgrade guide](https://docs.espocrm.com/administration/docker/installation/)
