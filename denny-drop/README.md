# Drop on Umbrel

A private storefront for your DRM-free game collection

Drop serves your own DRM-free game files. Manage the collection in a browser and install games with the Drop desktop client on each player’s computer.

## First launch

1. Install Drop and open its app logs in Umbrel. Find the line ending in **in a browser to get started with Drop** and copy the complete `https://…/setup?token=…` link. This private link gives access to the first-run wizard. If the app restarted before you claimed it, use the newest link.
2. In the wizard, choose **Register as admin** under simple authentication. Registration opens in a new tab. Create your own account, then return to the wizard.
3. Open the library step and create a source. Give it a name, choose the Drop-style filesystem layout and enter `/library` as its base directory. Finish the wizard and sign in.

## Import and play

In Umbrel Files, place a copy of your game in **Downloads → Drop**. For example, `Downloads/Drop/Star Orchard/1.0/` can contain a launcher and the rest of the game files. In Drop’s admin library, import the game folder, then import the version and choose its platform and launch command. You can enter the metadata yourself. To use an existing collection, select it under **Folder access → Game library**. The path inside Drop remains `/library`.

Install the Drop desktop client on your gaming computer and enter the HTTPS address opened by Umbrel, including port `8857`. Trust your Umbrel’s local certificate authority on that computer when using its LAN name. For a public domain, set **EXTERNAL_URL** in Drop’s Umbrel settings to the full HTTPS origin your players will use. Invitations and downloads use this address. [Desktop clients and installation guides](https://droposs.org/docs/user/) · [Library layouts](https://droposs.org/docs/reference/library-sources/)

## Backups

Back up the selected game folder alongside the app data. For a manual filesystem backup, stop Drop first and copy `data/postgres` and `data/server` together. They hold the catalogue, accounts, uploaded artwork and server identity. Keep the originating Umbrel recovery material for the database credential.
