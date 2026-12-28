# html2rss on Umbrel

A feed generator for websites without an RSS link

Open the app through Umbrel. Enter a public listing URL, then use the app password from Umbrel as the access token. Respect site terms and use reasonable polling intervals. Do not enter private URLs or share the access token.

The signed RSS and JSON links under /api/v1/feeds/ are bearer links for feed readers. Keep them private. The creation endpoint and dashboard still require Umbrel authentication. The nested Customize endpoints require the application token. Browser rendering is disabled.

Save the links in your reader. They encode the feed configuration and depend on the stable signing secret derived by Umbrel. Back up the Umbrel installation and data/feeds for local feed definitions. A fresh seed invalidates existing links.
