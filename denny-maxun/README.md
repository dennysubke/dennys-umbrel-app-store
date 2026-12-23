# Maxun on Umbrel

[Maxun](https://www.maxun.dev) saves a repeatable web task as a robot. A robot can follow a recorded sequence of clicks, collect pages as Markdown or save screenshots for later comparison. The first example below works without an AI account.

## Your first run

1. Open Maxun from Umbrel. Trust your Umbrel HTTPS certificate on this device. The default address is [https://umbrel.local:28422](https://umbrel.local:28422). Use the actual hostname of your Umbrel if it differs.
2. Select **Register** and create a local account with your email and a unique password. Save the password. This package has no email recovery service.
3. Choose **Create Robot** → **Scrape**. Enter `https://example.com/`, name the robot **Example domain** and select **Markdown** and **Screenshot (Visible)**. Click **Create robot**.
4. Use the play button in **My Robots**. Open **Runs** and expand the result to read or download it. For recurring checks, use the clock beside the robot and confirm the time zone before saving.

**Crawl** follows links from a starting page. Set a small page limit first. **Extract** lets you select fields in a browser. Use only sites you have permission to access and respect their rate limits. Requests originate from your Umbrel. The built-in private address and webhook checks remain enabled.

## Access and integrations

Keep **Require Umbrel login** on. Maxun allows additional registrations. Give access only to trusted people. The dashboard, registration, stored screenshots and interactive browser sessions sit behind Umbrel. The Silo API, database and browser control ports have no host bindings. Screenshot links require a signed-in Maxun session and should be treated as private. Use separate installations for mutually untrusted users.

For scripts, generate a key under **API Key**. The `/api/robots` and `/api/sdk/` routes use Maxun key authentication directly so that a script can run without an Umbrel session. Keep the key private. On a client that trusts your Umbrel CA, set `MAXUN_API_KEY` in the environment for the following command.

```sh
curl --fail --show-error --silent \
  -H "X-API-Key: ${MAXUN_API_KEY}" \
  https://umbrel.local:28422/api/robots
```

AI is optional. For local inference, install [Ollama](https://apps.umbrel.com/app/ollama) on the same Umbrel, download a compatible model and select it in Maxun. The backend uses the Docker host on port 11434. Hosted AI providers receive the input you send them and may charge for usage. Google Sheets and Airtable OAuth credentials are not bundled. Maxun usage telemetry is off.

## Resources and backups

- The app includes a Chromium browser. Its container has a 2 GiB memory limit. **WORKER_CONCURRENCY** in Umbrel starts at two background jobs. Reduce it to one on smaller systems. Finish active jobs before changing settings or restarting.
- PostgreSQL 18 stores accounts, robots, schedules and run history in `data/postgres`. Silo stores captured images and uploaded documents in `data/objects`. Frequent screenshots can use considerable disk space. Monitor free space and keep separate exports of important results.
- Stop Maxun before taking a manual backup. Keep both directories and the recovery information for the original Umbrel together. Umbrel derives the sign-in, session, encryption, browser, storage and database secrets separately. A different seed can leave saved credentials unreadable.
- Use the same LAN hostname when restoring. Maxun stores absolute links to screenshots. Changing that name can break existing links.

## Package details

The six image indexes are pinned for Linux AMD64 and ARM64. Maxun 0.1.2 uses the separately versioned Maxun browser 0.0.3. Nginx serves the dashboard, Socket.IO and API on one HTTPS origin behind the Umbrel proxy. It uses the logo in the upstream frontend bundle for the editor. When upgrading, check the frontend placeholder and asset name against the new build.

The [original logo](https://github.com/getmaxun/maxun/blob/v0.1.2/src/assets/maxunlogo.png) is shown on a dark background for the store. The gallery shows a local instance with sample data. See the [upstream source](https://github.com/getmaxun/maxun/tree/v0.1.2), [license](LICENSE), [release notes](https://github.com/getmaxun/maxun/releases/tag/v0.1.2) and [documentation](https://docs.maxun.dev/).

[Umbrel package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Maxun issues](https://github.com/getmaxun/maxun/issues)
