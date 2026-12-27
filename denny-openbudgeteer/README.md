# OpenBudgeteer on Umbrel

A bucket budgeting tool for planning expenses and tracking account balances

Open the app through Umbrel, then sign in as admin using the app password shown in Umbrel. The local account is shared. Create an account for each bank balance, set up buckets and enter or import transactions. The interface uses US English and dollar formatting. No bank credentials or external database are required.

Stop the app before backing up data/postgres, data/valkey and data/keys together. The backup contains private financial records, session data and signing keys. Protect it and keep your original Umbrel seed. Restore with the same app ID, file ownership and database major version.
