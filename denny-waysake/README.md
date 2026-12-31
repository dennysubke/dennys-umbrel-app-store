# Waysake on Umbrel

A travel journal that groups photos into trips and stops

## First import

Open Waysake over trusted HTTPS using the Umbrel device name. Use the generated app password shown by Umbrel, then pick Alex or Sam. These are the upstream household profiles. They identify contributions, not access boundaries. Keep both logins private. Use the browser, not the companion app or import shortcut: API calls also require an authenticated Umbrel session.

Select a few photos with dates and GPS information and review the proposed trip before confirming. Photos without location data can still appear in the library. Offline geocoding runs locally. Opening trip maps can disclose your IP address and the requested map area to OpenFreeMap (map data © OpenStreetMap contributors). Keep precise travel history private. Large imports need space for originals and previews, and videos take additional processing time.

## Recovery

Stop Waysake and back up all of `data/library`, including `atlas.sqlite`, sidecar files and media. Keep a second copy of the originals. Restore the entire directory while stopped with ownership 1000:1000, start the same version and verify an original download before updating. Use the password currently shown by Umbrel after migration. No updater or host access is included.
