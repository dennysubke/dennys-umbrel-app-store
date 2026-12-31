# ImmichFrame on Umbrel

A digital photo frame for your Immich library

## First frame

Use trusted HTTPS and sign in to Umbrel. Append `/admin` to this app’s origin and sign in with the generated password shown by Umbrel. The password set by Umbrel takes precedence over changes in the settings database. In Accounts, add the HTTPS origin of an Immich 4.0.0 or newer server reachable from the container, not localhost. The server certificate must be trusted by the container. A separate interactive login proxy in front of Immich can prevent API access. Never turn off Umbrel authentication to work around this.

Create a separate Immich account with only the photos you want displayed. Issue a dedicated API key with `album.read`, `album.statistics`, `asset.view`, `asset.read`, `asset.statistics`, `face.read`, `memory.read`, `person.read`, `person.statistics` and `tag.read`. Save, then open `/` in an authenticated browser. Select a holiday album and hide location labels on shared displays. Album filters are not access controls. Keep the screen physically secure: the browser has a signed-in Umbrel session.

## Data and recovery

Administrators can read the key. Protect the SQLite database and backups as credentials. Stop the app before copying or restoring the complete `data/config` directory, preserve ownership 1000:1000 and check the slideshow after startup. Retain a separate backup of your Immich originals. Revoke the key in Immich when retiring the frame. Optional weather and calendar integrations can disclose location or schedule data to their providers; neither is needed for a slideshow.
