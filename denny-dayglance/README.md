# dayGLANCE on Umbrel

A daily planner for time blocks, goals and routines

## Planning a day

Open the app through Umbrel in a trusted, persistent browser profile. Skip the tour or follow it, select Inbox and add a task. Drag it to the timeline to reserve a time slot. No additional dayGLANCE account is needed.

## Where the data lives

Only the application files are served by Umbrel. Your browser stores the planner in local storage and IndexedDB for the current origin. A different port, host, browser profile or device has a separate planner. Browser caches may remain available after logout. Do not rely on private browsing for storage or use a shared browser profile.

Press B to open the backup menu and download a local backup. Keep it private and test restoring in another profile before changing addresses, clearing data or uninstalling. A server backup cannot recover these browser records.

## Local edition

The upstream static build is served with an internal network and same-origin connection policy. The optional Node proxy is not started. Do not configure external sync, remote calendars or cloud integrations; their controls may still appear. The app does not ship desktop bridges or mobile companions.
