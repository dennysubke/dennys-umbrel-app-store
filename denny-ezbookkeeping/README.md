# ezBookkeeping on Umbrel

A personal ledger for tracking expenses and account balances

## First ledger

Open the app through Umbrel. Choose **Create an account**, supply your own username, email and a unique password, and select your currency. Add accounts, then enter an expense and review the transaction calendar. Do not share Umbrel credentials. Registration is available only through the authenticated proxy. No outbound mail or password reset by email is configured. Keep a separate copy of two-factor recovery codes.

## Local storage

This package uses SQLite and local attachment storage. Map tiles are disabled and exchange rates are user maintained. It has no direct host ports. Back up `data/ledger` and `data/files` together with the app stopped. Preserve file ownership and the same Umbrel recovery material. Encrypt backups and exports; a spreadsheet alone does not include receipt files.

## Credits

[ezBookkeeping 2.2.0](https://github.com/mayswind/ezbookkeeping/tree/v2.2.0). Original icon: `public/touchicon.png`. Three English views from the [upstream desktop montage](https://raw.githubusercontent.com/wiki/mayswind/ezbookkeeping/img/desktop/en.png); monetary amounts are hidden in the source.

MIT License

Copyright (c) 2020-2026 MaysWind (i@mayswind.net)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
