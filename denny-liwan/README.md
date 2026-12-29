# Liwan on Umbrel

A lightweight analytics dashboard for websites and custom events

Open Liwan through Umbrel. Sign in as admin with the generated app password and change it under your account settings. Add an entity for your website, create a private project and attach the entity. Use the tracking snippet provided by Liwan on your site.

Only /script.js and /api/event accept requests without an Umbrel session. The dashboard, including shared reports, remains behind Umbrel login. Visitors must be able to reach the collector. For an external site, publish just those two paths via your own HTTPS proxy and adapt the script URL. Without trusted client IP forwarding, visitor counts may group several visitors together. No public access or location database is configured for you.

Back up the entire state directory with the app stopped. Keep the tools directory separate from the analytics data. The startup helper uses the official CLI to create the first administrator only when there are no users.
