# Medama on Umbrel

A cookie-free analytics dashboard for your websites

Open Medama from Umbrel. Use the initial administrator login documented in the upstream [first-run migration](https://github.com/medama-io/medama/blob/v0.6.3/core/migrations/migrations.go#L174-L202). Change the password immediately under Settings → Account. Never reuse your Umbrel password.

Choose Add Website and enter the hostname without a scheme. Add the tracker from Settings to a site you control. Only /script.js, /api/event/ping and /api/event/hit are reachable without Umbrel authentication. Clients must trust the local certificate and reach the device. Anyone with network access can submit events, so keep this on a trusted network. Respect consent requirements and avoid personal data in URLs.

Stop Medama before backing up the whole data/medama directory, including both databases. Restore it with the original permissions.
