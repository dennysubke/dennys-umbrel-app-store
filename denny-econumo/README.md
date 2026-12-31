# Econumo on Umbrel

A household budget for planning expenses and savings together

## First budget

Choose **Sign up** and use a unique password. Sign in, add a cash or checking account and set its opening balance. Choose your currencies and set up a monthly plan. Save recovery information securely. Do not rely on email invitations or password resets: no mail server is configured. Do not share Umbrel credentials.

## Privacy and data

The upstream build enables product analytics for new accounts. The bundled local nginx proxy restricts scripts and connections to the same origin, blocking the external collector even before you can opt out. Turn analytics off in your account as well. External apps, custom API servers, SimpleFIN and automatic currency updates are disabled. The backend runs on a private internal network. No external bank or cloud account is required.

Stop the app before copying `data/ledger` in full. Restore with original ownership and permissions. Protect backups as sensitive financial data.

## Credits

[Econumo v1.10.0](https://github.com/econumo/econumo/tree/v1.10.0). Original logo from `web/public/img/logo.png`. Family budget image from `docs/screenshots/budget.png`; other views from an isolated instance with fictional accounts.

MIT License

Copyright (c) 2026 Dmitry Kuznetsov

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
