# Phoenix Server on Umbrel

A Lightning wallet with automatic channels and Phoenixd Dashboard

## Before you receive money

1. Install the local HTTPS certificate on a trusted device. Open Phoenix Server from your Umbrel home screen, normally at `https://umbrel.local:9741`. Keep Umbrel login enabled and restrict access to the wallet owner.
2. Unlock the dashboard with **Phoenix Server → Settings → Default credentials** in Umbrel. No username is required. In the dashboard open **Settings → Security → Manage → Change Password**. Use a unique password. Umbrel continues to display the original password after a change.
3. Open **Settings → Wallet Seed → View Seed Phrase** and re-enter your dashboard password. Write down all 12 words in order, keep them offline and hide them again. Never share them, put them in a support request or use the same seed concurrently on a phone or another server.
4. Check **Node** for the connection and **Tools** for the estimated liquidity cost. **Receive** creates an invoice you can share as a QR code. Creating an invoice does not fund the wallet. Verify the destination, amount and fees before sending a payment.

## Costs and privacy

This package creates a fresh **Bitcoin mainnet** wallet. It runs the official [ACINQ server](https://github.com/ACINQ/phoenixd/releases/tag/v0.9.3) with its standard non-interactive startup. Read [ACINQ’s server documentation](https://phoenix.acinq.co/server) and [automatic liquidity terms and costs](https://phoenix.acinq.co/server/auto-liquidity) before installing. The server needs outbound connections to ACINQ and public Electrum servers. The browser may contact mempool.space for network data and CoinGecko for exchange rates.

ACINQ manages liquidity and charges fees. When a payment needs more capacity, opening or enlarging a channel can incur both a service fee and a mining fee. A small payment may go entirely toward non-refundable fee credit. Check fee credit separately from spendable funds.

| Umbrel setting | Initial value | Meaning |
| --- | --- | --- |
| AUTO_LIQUIDITY | 2m | Request 2,000,000 sats of inbound capacity when needed. Set to off to disable automatic purchases. |
| MAX_MINING_FEE | 20000 | Cap the mining fee for a liquidity operation at 20,000 sats. |
| MAX_FEE_CREDIT | 50k | Allow up to 50,000 sats of fee credit. Choose off to decline new fee credit. |

## Storage and recovery

Stop the app before a manual backup. Protect a complete, encrypted copy of **data** off the device. It contains the seed and API credential in **keys**, channel state, payment history and configuration in **wallet**, and dashboard settings, contacts and schedules in **postgres**. Keep the Umbrel recovery information separately. The dashboard password does not encrypt these files.

Do not uninstall a funded wallet or start two copies. Never start an old channel database as a rollback or mix data from different backups. A seed alone does not reproduce the local transaction and channel database. If recovery is needed, keep the original stopped and consult [ACINQ](https://github.com/ACINQ/phoenixd) about the current recovery procedure before bringing the wallet online. Check recurring payments before restoring access.

## Integration

[Phoenixd Dashboard](https://github.com/MiguelMedeiros/phoenixd-dashboard/tree/0b2e84d700bc506e0ee999c6022a42e7837dc5f1) uses a single local server. Umbrel fronts the dashboard, REST requests and authenticated WebSocket over one HTTPS port. The gateway adapts the two embedded localhost URLs in the pinned browser build. The offline worker does not cache wallet data. Only the backend gets read-only access to the credentials needed for payments and the password-protected seed viewer. No host Docker socket, tunnel controls, terminal, extra apps, remote wallets or externally reachable wallet API are configured. This package cannot act as a public backend for other apps.

If the wallet is offline, check the device clock, DNS, Electrum and ACINQ connectivity. The wallet API starts after its first network connections. Check the app status without posting credentials, seed words, payment data or raw logs. A missing seed alongside existing wallet data stops startup to prevent creating a replacement wallet.
