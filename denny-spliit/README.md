# Spliit on Umbrel

A shared expense tracker for trips and everyday bills

## Split a bill

1. Open Spliit from your Umbrel dashboard. Use the hostname on your local HTTPS certificate, usually `https://umbrel.local:18273/groups`.
2. Create a group, enter the participants and pick a currency. To change the preset for future groups, set `DEFAULT_CURRENCY_CODE` in Umbrel app settings to a three-letter code such as `EUR`, `USD` or `CHF`.
3. Add an expense, choose who paid and select everyone who shared it. For an uneven split, open **Advanced splitting options**.
4. Open **Balances** to see who owes whom. Choose **Mark as paid** after a real payment and save the reimbursement. Spliit records repayments without moving money.

## Access and privacy

Umbrel protects the app, its API and its exports. Spliit has no accounts of its own. Anyone who can access the app and has a group link can read and change the group. Send links only to people who already have authorized access. Never share your Umbrel password or expose the web container directly.

Save each group link somewhere private. Recent groups, favorites and the participant you select are stored in that browser. A new browser may show an empty list even when the groups are still on your Umbrel. Open a saved link and select your name to return.

The default setup needs no third-party accounts or other Umbrel apps. Foreign-currency conversion can send a date and currency code to Frankfurter from your browser. Analytics, receipt uploads and AI integrations are disabled.

## Data and recovery

Use **Expenses → Export** for a CSV or JSON copy of a group. Keep exports private. A group you explicitly delete can be restored from its link for 30 days. A daily job removes groups past this deadline.

The package runs the official Spliit 1.30.0 and PostgreSQL 17.12 images on AMD64 and ARM64. Only the Umbrel proxy exposes a port. A dedicated database role owns the Spliit database. Its credentials and the cleanup key are derived from Umbrel's secret.

Use Umbrel backups. For a manual backup, stop the app and save the complete private `data` directory with its permissions. Restore it while the app is stopped on the same Umbrel installation. Keep your Umbrel recovery information and saved group links safe. For a move to a new device with different secrets, plan a logical PostgreSQL dump and restore using the new installation's database credentials.

[Source](https://github.com/spliit-app/spliit) · [Release notes](https://github.com/spliit-app/spliit/releases/tag/1.30.0) · [MIT license](https://github.com/spliit-app/spliit/blob/1.30.0/LICENSE)
