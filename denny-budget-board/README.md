# Budget Board on Umbrel

A monthly budget planner for spending, savings goals and net worth

Register a local account after signing in through Umbrel. Use a strong password and keep it safe. There is no email verification or password reset service. Anyone with access through Umbrel login can register another local account.

Add a financial institution, create your accounts and enter transactions or import a CSV. The API and database use private networks. Automatic sync and update checks are off. External bank connections, SMTP and OIDC are not part of this package.

Stop Budget Board before backing up data/postgres and data/keys. Restore both together with the same app secrets, PostgreSQL major version and file ownership. Protect these backups as sensitive financial data.
