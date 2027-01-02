# This Week in Past on Umbrel

A slideshow of photos from this week in previous years

### First slideshow

1. In Umbrel Files open the app folder under Apps → This Week in Past. Copy a few trusted JPEG files into `data/photos/`. The web page has no upload form. An empty folder produces no slides.
2. Restart the app to index new files immediately or wait for the nightly scan. Allow extra time for a large library. Open the app through Umbrel over HTTPS. No second account is needed.
3. Try a photo with an EXIF capture date within three days of today’s month and day. Dates are compared by month and day, not ISO week or year. A random selection fills in when nothing matches.

Click left or right to navigate, or the center to pause and resume. Slides advance every 30 seconds. Add `?RANDOM_SLIDESHOW=true` to the app URL for a shuffle or `?DEBUG=true` to see file details while paused. The eye hides a slide from rotation; it is not access control. To restore it, use the authenticated upstream `DELETE /api/resources/hide/{resource_id}` endpoint with its ID from `GET /api/resources/hide`.

### Privacy and storage

Only place copies you are comfortable sharing with all app users here. Metadata and coordinates can be visible. No shared home, Nextcloud or network drive is mounted. The app reads `data/photos/` without write access and stores its index, cache and hidden selections under `data/state/`. Weather is disabled. Local place data comes from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No API key is required. Keep Umbrel authentication on.

Stop the app before backing up both folders together. Restore both to the same paths while stopped, retain file permissions and start again. Keep an independent backup of originals outside the app before uninstalling. A network-disabled helper supplies the HTTP health probe because the upstream image contains no shell.

[Source and usage](https://github.com/RouHim/this-week-in-past/tree/4.1.24) · [Container tags](https://hub.docker.com/r/rouhim/this-week-in-past/tags)
