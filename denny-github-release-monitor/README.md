# GitHub Release Monitor on Umbrel

Keep track of release notes and security updates for the projects you use. This package runs [GitHub Release Monitor 2.6.2](https://github.com/iamspido/github-release-monitor/releases/tag/v2.6.2) on Linux AMD64 and ARM64.

## First launch

1. Open the app from Umbrel. The default address is [https://umbrel.local:28404](https://umbrel.local:28404). Trust Umbrel’s local HTTPS certificate on your device.
2. Keep **Require Umbrel login** enabled. Umbrel is the only sign-in for this shared dashboard. Turning that setting off would let anyone who can reach the app read your release notes, change settings and edit the repository list.
3. Paste a public project URL such as `https://github.com/iamspido/github-release-monitor` into **Add Repositories**. Use one URL per line. Optionally add tags to group projects, then click **Add Repositories**.
4. Choose **Refresh** for an immediate check. Click **Mark as seen** on a release to clear its highlight. Use the gear on a project to follow specific releases, such as a beta or release candidate.

The app checks releases in the background while Umbrel is running. It never installs the updates it finds. The default filter tracks stable releases. The **Settings** page lets you change the language, check schedule, filters and security highlighting. **Import** accepts repository JSON and Docker Compose YAML with supported image references. Review the proposed repositories before confirming.

## Optional access tokens

Use Umbrel’s app settings to set environment variables and restart the app after saving. Only add credentials on a trusted device. Administrators can read these values. Everyone with dashboard access can see release details from the connected repositories.

| Service | Configuration |
| --- | --- |
| GitHub | Public projects work without a token. If you hit the API limit, set `GITHUB_ACCESS_TOKEN` with public read access only. |
| GitLab | Add other trusted hosts to `GITLAB_ADDITIONAL_HOSTS`. For private projects use `GITLAB_ACCESS_TOKENS` or `GITLAB_DEPLOY_TOKENS`. |
| Codeberg | For private projects use `CODEBERG_ACCESS_TOKEN` with repository read access. |
| Forgejo | Set `FORGEJO_ADDITIONAL_BASE_URLS` to trusted server URLs including the scheme and any subpath. Use `FORGEJO_ACCESS_TOKENS` for private projects. |

Use commas between entries. See the [provider configuration](https://github.com/iamspido/github-release-monitor/blob/v2.6.2/example/github-release-monitor/.env) for token formats. The container must be able to resolve and reach each host.

## Email and Apprise

Both channels are optional. The dashboard works without them.

- **Email.** Set `MAIL_HOST`, `MAIL_PORT`, `MAIL_FROM_ADDRESS` and `MAIL_TO_ADDRESS`. Add `MAIL_USERNAME` and `MAIL_PASSWORD` if required. Port 465 uses implicit TLS. For STARTTLS use the port recommended by your provider, usually 587.
- **Apprise.** Set `APPRISE_URL` to a reachable Apprise API endpoint, for example `https://alerts.example.org/notify/your-key`. Configure destinations on that server. A browser login or a service URL for an individual chat provider cannot serve as this endpoint.
- **Delivery.** Open the test page using the flask icon to check your configuration. A test message goes to the configured destination. In Settings choose **Batched** to group releases from one check. Review whether to include release notes before sending private updates to another service.
- **Scheduling.** Set `TZ` to a time zone such as `Europe/Berlin` for scheduled checks. Browser timestamps follow your device. Links in messages use the local Umbrel HTTPS address unless you set `BETTER_AUTH_URL` to a custom HTTPS origin.

## Data and access

The official multi-architecture image runs as UID and GID 1000 to match Umbrel’s data folder. The container has a read-only root filesystem and a separate Docker network. Only Umbrel exposes the web service. The app uses upstream’s External authentication mode and an installation-specific key derived by Umbrel.

Back up `data/monitor` and the app settings. The directory includes the repository list, preferences, pending notifications, version marker and SQLite state. Stop the app before copying files manually. A JSON export of your repositories covers only part of this data.

[Source and original icon](https://github.com/iamspido/github-release-monitor/tree/v2.6.2) · [License](LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-github-release-monitor) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
