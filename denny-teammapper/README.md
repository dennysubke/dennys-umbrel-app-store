# TeamMapper on Umbrel

A shared canvas for branching ideas into mind maps

## First map

Open the app and choose **Create mind map**. Select a node and use the floating add button to create its first branch. Click the canvas to finish editing. Open the map in another authenticated browser to follow changes. No separate TeamMapper login is required. Do not share Umbrel credentials.

## Access and retention

Treat the full URL, including its fragment, as an editing credential. Keep a private bookmark and do not post links publicly. An address without the editing fragment can still reveal the map to someone with Umbrel access. Do not put secrets in your maps. Remote pictograms and AI generation are disabled; the app and database use isolated networks.

The daily cleanup can remove maps after 3,650 days of inactivity. Export JSON for an editable copy or SVG for a drawing. A JSON export is not a full database backup. Stop the app before backing up `data/postgres` and restore with the same Umbrel recovery material and PostgreSQL major version. Keep backups encrypted and preserve owners and permissions.

## Credits

[TeamMapper](https://github.com/b310-digital/teammapper/tree/v0.4.4-8), MIT. Original mark from `docs/teammapper-logo.png`. Screenshots show a fictional radio programme planned on an isolated instance.
