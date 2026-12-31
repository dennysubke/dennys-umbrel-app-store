# Kener on Umbrel

A private status page for services and incidents

## First visit

Open the app with your Umbrel HTTPS hostname, then visit `/account/signin` on that same origin. Create the first administrator immediately, save the password in a password manager and keep this hostname. Email recovery needs a separately configured mail service. Use Monitors to add HTTP checks for services you control. Choose which checks to show under Pages and publish updates under Incidents.

## Local defaults

A read-only seed replaces the upstream external demo checks with a local HTTP check of Kener itself. It is not proof of external availability. When the monitors table is empty, the seed runs again at startup. The web service needs outbound access for user-defined monitors. No raw socket capabilities are granted. Umbrel login protects all routes, including status pages, badges and API paths, so public embeds and third-party clients are not supported.

Stop the app before backing up the SQLite database directory and Redis data together. Preserve the Umbrel seed for the derived signing key. The logo comes from `static/logo.png` in the MIT-licensed Kener release.
