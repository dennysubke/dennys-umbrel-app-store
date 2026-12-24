# Faved on Umbrel

A bookmark manager with nested tags and visual previews

## Set up your library

1. Install **Faved** from Denny’s Umbrel App Store. Trust the Umbrel HTTPS certificate on your device and leave **Require Umbrel login** enabled.
2. Open Faved from Umbrel or visit [your local app](https://umbrel.local:14446/). If you renamed your Umbrel, use its local hostname.
3. Choose **Create Database**. Under **Create User Account**, enter a username and a unique password. Select **Create User**. Save these credentials in a password manager. There is no default Faved password or email reset.
4. Choose how you want to save links or select **Skip for now**. For a browser export, select the HTML file under **Import Bookmarks** and choose **Import Browser Bookmarks**. Your folders become nested tags. You can also import from the settings later.

## Try it out

Save a link with the tag `Trips/Scotland`. Add a note about the place, then pin **Scotland** in the sidebar. Switch to cards to browse by image or use the table to tag several links together.

Install the bookmarklet from your own instance. Open Faved and sign in to Umbrel in the same browser first. Tools that cannot complete the Umbrel login may be unable to save links. Keep the login enabled, especially if you skipped the Faved account step.

## Storage and privacy

- The SQLite database in `data/faved.db` holds the account, bookmarks, notes and tags. Preview images are cached under `data/img`. Back up the entire app with Umbrel. For a manual copy, stop the app first. A restart can require signing in again.
- The collection stays on your Umbrel. Requesting metadata or previews contacts the website or its image host. Faved checks for new versions at `api.faved.dev`. Install updates through Umbrel.
- The official AMD64 and ARM64 image runs as UID and GID 1000 on a private bridge. Only the Umbrel proxy publishes a port. No external database, API key or Docker socket is required.

[Project](https://github.com/denho/faved) · [Guides](https://faved.to/docs/getting-started/introduction) · [Release notes](https://github.com/denho/faved/releases/tag/v2.10.2) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)
