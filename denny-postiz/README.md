# Postiz on Umbrel

A social media calendar for planning and publishing posts

Install **Postiz** from Denny’s Community Store and open it from the Umbrel dashboard. Choose **Open over HTTPS** if Umbrel asks, then choose **Sign Up** to create the first account. Returning users can open the same icon to reach their calendar. The app ID is `denny-postiz` and the web port is `4007`.

## Connect a channel

Bluesky accepts a handle and app password directly in **Add Channel**. For a network such as LinkedIn or Instagram, point a public HTTPS domain at Postiz. Open the Umbrel app settings, set `POSTIZ_PUBLIC_URL` to that origin and add the provider’s environment variables to the **postiz** service. Save, open Postiz at the configured address and register the exact redirect URI shown in the provider guide. Providers that retrieve images or videos must also be able to reach media at this address.

By default, links use the Umbrel HTTPS hostname on port 4007. HTTP bookmarks on the LAN switch to HTTPS automatically. To use a LAN IP for generated links, set `POSTIZ_PUBLIC_URL` to its HTTPS address including the port. An explicitly configured HTTP origin keeps plain HTTP available. Public sign-up closes after the first account. You can reopen it with `DISABLE_REGISTRATION=false` in the same settings.

[Provider setup guides](https://docs.postiz.com/self-host/providers/overview) · [Postiz configuration](https://docs.postiz.com/self-host/configuration/reference)

## Configuration and data

As an alternative to Umbrel’s environment settings, put provider keys in `data/postiz/config/postiz.env` under the app’s data directory, one `NAME=value` per line, then restart Postiz. Umbrel environment settings take precedence. Keep this file and backups private.

The package uses the Temporal-based preview’s existing database, Redis, Temporal and upload directories. Back up the entire app data directory and your Umbrel recovery information before upgrading. An older installation that predates Temporal and still uses the top-level `data/uploads` directory needs the upstream migration before switching to this package.

[Postiz migration guide](https://docs.postiz.com/self-host/installation/migration) · [Upstream release](https://github.com/gitroomhq/postiz-app/releases/tag/v2.26.1)
