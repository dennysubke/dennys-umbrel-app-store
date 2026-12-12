# Norish on Umbrel

A shared cookbook, meal planner and grocery list

## Plan your first dinner

1. Install **Norish** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open it from the dashboard over HTTPS. On first launch Norish loads the Open Food Facts ingredient catalogue, which can take a few minutes.
2. Select **Sign up** and use your own email address and a new password. The first account becomes the server owner. Registration then closes automatically.
3. Paste a recipe link into the search bar or write a recipe yourself. Set the number of servings and choose a day in **Calendar**.
4. Under **Groceries**, add staples to **Pantry**. Add the recipe to your shopping list and Norish skips those ingredients. Check off the rest as you shop.

## Share a household

If someone else needs an account, temporarily open registration in **Settings → Admin**. Close it once they have signed up. In **Settings → Household**, generate a one-time code and have them enter it within a minute. Joining merges their groceries, pantry and meal plan with yours.

Umbrel login protects setup and all routes by default. Keep it enabled while creating the owner account. For household members with their own Norish logins, you can turn off **Require Umbrel login** for this app on a trusted network after setup. This also exposes the Norish login page and any public share links to anyone who can reach the app. Keep your Umbrel password private.

Use the dashboard’s HTTPS address on port **8947**. The optional **TRUSTED_ORIGINS** setting accepts additional HTTPS origins you control, including any nonstandard port. A reverse proxy must forward WebSocket upgrades on `/trpc`. The built-in address remains the sign-in callback origin.

## Imports and backups

- Norish contacts the recipe website when you import a link. Obscura renders pages that need a browser. Access to private addresses stays disabled. The ingredient catalogue refreshes nightly from Open Food Facts via GitHub.
- Plain-text and photo imports need an AI provider. No provider or API key is preconfigured. If you choose an external provider, it receives the content you submit for processing.
- This is a beta release. Back up the entire app with Umbrel. Restore `data/postgres`, `data/uploads` and `data/valkey` together. **Keep the hidden file `data/uploads/.norish/master-key.json` with its matching database.** Norish needs it to decrypt stored data. Protect backups like passwords.
- The recipe archive export includes recipe media. It leaves out server settings and accounts, so keep a full backup as well.

## Package details

The web app runs as UID 1000. Umbrel sends requests to its internal port 3000. PostgreSQL and Valkey share an internal network with the app, separate from the page renderer. Each service credential is derived independently for this installation. The app creates its own master key so you can rotate it under **Admin → System**.

All four images are pinned by multi-platform digest for Linux AMD64 and ARM64. The store gallery uses the [official Norish screenshots](https://github.com/norish-recipes/norish/tree/v0.28.0-beta/apps/web/public/brand/screenshots) and [app icon](https://github.com/norish-recipes/norish/blob/v0.28.0-beta/apps/web/public/brand/icon-512.png).

[Norish](https://norish.dev) · [Documentation](https://docs.norish.dev) · [Source and license](https://github.com/norish-recipes/norish/tree/v0.28.0-beta) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
