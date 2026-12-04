# Monline on Umbrel

A budget planner for subscriptions and recurring payments

Install Monline from Denny’s Community Store and open it from your Umbrel dashboard. On first launch, choose **Start a new installation** to create the administrator account, or restore a full Monline `.tar.gz` backup. The setup wizard fills in the server URL from your browser. Open the app at the address you intend to use for invitation and account links.

## Start tracking a subscription

1. Choose your currency and monthly budget during setup. You can skip email setup and configure reminders later.
2. Open **Subscriptions → Add subscription**. Select a category, then enter the amount, billing cycle and next payment date.
3. Open **Calendar** to see when the payment is due. Configure delivery channels in **Administration → Channels** and reminder times in **Settings → Notifications**.

## Storage and backups

Monline stores its SQLite database, logos and payment attachments under `data/monline` in the app’s data directory. For a full instance archive, open **Import/Export** as the administrator and confirm your password. To move the installation, restore the archive on the first-launch screen and check the server URL in Administration.

The app ID is `denny-monline`. Umbrel serves Monline over HTTPS on port `8848`, including the secure browser features used by PDF statement imports. This release recognizes statements from Enpara, DenizBank and Garanti BBVA.

[Monline](https://github.com/caglaryalcin/Monline) · [Release notes](https://github.com/caglaryalcin/Monline/releases/tag/v1.22.1)
