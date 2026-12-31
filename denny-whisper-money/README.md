# Whisper Money on Umbrel

A personal ledger for account balances, cash flow and budgets

## First entry

Register with a unique password. No email verification is required. Finish onboarding without connecting external accounts, choose a currency and add a checking or savings account with an opening balance. Select **Details →** to review its history or **Update balance** to record a new amount. Keep your credentials safe; there is no SMTP service.

## Data and isolation

Only the Umbrel proxy is exposed. Local registration is available behind it. The app and MySQL run on internal networks. Use manual accounts, not the optional paid banking or AI integrations. Telemetry is disabled. The database user has access to the application database only. Stop the app before backing up `data/mysql` and `data/storage` together with your original Umbrel secrets using a protected backup. Restoring only the database without the original encryption key can make records unreadable.

## Attribution

[Whisper Money contributors, version 1.0.2](https://github.com/whisper-money/whisper-money/tree/v1.0.2) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [Upstream license](https://github.com/whisper-money/whisper-money/blob/v1.0.2/LICENSE.md). Noncommercial use only. The upstream image runs unmodified. The original bird icon is resized for the store; screenshots of fictional data are framed and captioned for this package. No endorsement implied.
