# NoticeDeck on Umbrel

[NoticeDeck](https://github.com/ItsNoted/NoticeDeck) is a noticeboard for teams and communities. Give each group its own feed, pin important posts and print a QR flyer for the door. Readers do not need an account.

## First sign-in

1. Open NoticeDeck from the Umbrel dashboard. The usual address is [https://umbrel.local:18952/admin](https://umbrel.local:18952/admin). Use the actual hostname of your Umbrel and trust its local certificate authority on each device.
2. Sign in to Umbrel if prompted. For NoticeDeck, use **NoticeDeck** as the username and the **app password shown by Umbrel**. Keep this password private. The installer uses the one-time setup code and sets the password before the web server starts. No terminal access is needed.
3. Choose **Notices → General → New notice**. Add the short alert text, optional details and a link. Publish now or set **Publish at** in your browser’s time zone. **Post to deck only** skips the phone alert.
4. Open **Public feed** and share that address with readers. For a printable QR code, go to **Decks**, open the settings gear for a deck and choose **Download PDF** or **Download PNG**. Try the link on a reader’s phone before printing.

## Who can read the board

Keep **Require Umbrel login** on. It protects the admin pages and the NoticeDeck sign-in form. The reader pages, RSS, icons and browser notification endpoints are reachable without an Umbrel account. Anyone who can reach the app can read public posts, including over an enabled remote route. Use a trusted network and share HTTPS links. Do not forward the app port directly from your router.

- **Public decks** are the default. Readers can use the RSS icon on each feed. Turning RSS off leaves the board public.
- **Protected decks** require a separate shared password. Set one under **Decks → Settings** before posting sensitive details. Share the password separately from the flyer. Deck names remain visible. Direct post links require the same password and RSS is unavailable. Copies of previously public notices cannot be recalled.
- **Flyer addresses** follow the URL you used to open the app. If readers use another trusted HTTPS address, set **NOTICEDECK_PUBLIC_URL** in the app’s environment settings on Umbrel. Include any nonstandard port. This only changes the links printed on flyers and does not configure remote access.

## Optional phone alerts

In **Push**, enter a contact email and choose **Set up and enable**. Subscribers can use the bell to select decks on a device with trusted HTTPS. On iPhone and iPad, add the board to the Home Screen and open it there first. **Push → Send test to this device** checks one subscribed device.

The server needs outbound HTTPS access to browser push providers. They receive the contact address and carry encrypted alerts. Short messages can appear on lock screens. Protected decks default to alerts off. Use the generic alert option to avoid showing notice text. Provider acceptance does not confirm delivery. Reading and posting work without push.

## Storage and updates

The first start needs GitHub and PyPI. The installer verifies the [NoticeDeck source](https://github.com/ItsNoted/NoticeDeck/tree/89c1f1e77424ee37135d283ad7e00b44b002c18b) and 37 pinned dependencies for Python 3.12. The project identifies itself as 0.1.0 and has no tagged release at this revision. The store uses the short commit ID. Both AMD64 and ARM64 use the same pinned Python image.

Back up the complete **data/board** folder with the app stopped. Its SQLite database contains the notices, account, deck settings, site branding, schedules, push keys and subscriptions. Keep backups private. A restore preserves the original admin password. Keep a copy of that password if moving to a different Umbrel. The **data/runtime** cache can be rebuilt and is excluded from backups. Moving the app’s storage moves both folders.

The installer has no access to the board. A separate offline step uses NoticeDeck’s own password rotation on first start. The web service runs without root privileges, with a read-only runtime and no directly published container port.

[Upstream documentation](https://github.com/ItsNoted/NoticeDeck#readme) · [MIT license and copyright](https://github.com/ItsNoted/NoticeDeck/blob/89c1f1e77424ee37135d283ad7e00b44b002c18b/LICENSE) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
