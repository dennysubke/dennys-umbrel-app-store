# Workout Tracker on Umbrel

A training log for GPS workouts, personal records and daily measurements

Open Workout Tracker through Umbrel. Sign in as admin with the app password shown by Umbrel. On first start a loopback-only process replaces the upstream initial password before the web interface opens. Subsequent starts preserve any password you set in the app. Add other accounts through the admin panel.

Upload training files through the web interface. Remote geocoding and automatic imports are disabled. Map providers can receive tile requests from the browser. Shared links still require Umbrel authentication.

Stop the app before backing up data/workouts and data/imports. Restore both directories together with their original ownership. Protect these files as sensitive location and health information.
