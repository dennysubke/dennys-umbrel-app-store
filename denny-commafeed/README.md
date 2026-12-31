# CommaFeed on Umbrel

A personal RSS reader for news and blogs

## First subscription

Open CommaFeed and create an administrator account. Use a unique password with at least 12 characters. Keep it safe; email recovery is not configured. Choose Subscribe, enter the URL of a public RSS or Atom feed, select Next and confirm its name. Open a headline to mark it as read. Use the display settings to adjust scrolling and unread counts.

## Privacy and connections

Feed updates and icons contact the publications you subscribe to. Articles may contain externally hosted media. Use trusted public feeds only; do not enter URLs containing access keys. Requests to local addresses are blocked. Self-registration and the demo account are disabled. The Umbrel login protects all routes, including API endpoints. Standalone feed clients and external sign-in are not configured.

## Backup and restore

Subscriptions, user settings and read status live in an embedded H2 database under data/state. Stop CommaFeed before copying the complete directory. Encrypt backups. To recover, restore the directory with ownership 1000:1000 while stopped, then start the same version. An OPML export alone does not include reading history.
