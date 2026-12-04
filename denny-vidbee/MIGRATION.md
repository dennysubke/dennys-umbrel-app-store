# VidBee 1.3.14 → 2.1.0 migration guide

Existing installations require the export and backup steps below before updating.
This package retains the smaller 2.1.0 transition from PR #82; upgrading to 2.5.0
requires the separate migration described below.

**Before exporting, do not click Stop or Update in Umbrel and do not remove the
old API container. Its unmounted settings may be permanently deleted. Use only
`docker stop denny-vidbee_api_1` to preserve the container for the export below.**

## Why the original PR needs preparation

The previous image (`8c7bb64d338d8f80b7c5fdb98132c6351e6d7abc`) runs its API through
`pnpm --filter ./apps/api run before-start`. Its working directory is
`/app/apps/api`; `web-settings.json` and uploaded cookie/config files are stored
under `/app/apps/api/.data`. The old Compose file does not mount this directory.
Updating removes the old container and therefore removes this state.

The new production image uses `/app/.data` and runs as the `node` user, UID 1000.
Adding a mount preserves future state but cannot recover the old container's
writable layer. Previously created databases/download directories may also be
owned by root. The candidate adds a one-shot, network-disabled root service to
change ownership only inside VidBee's two bind mounts before the API starts.
File permissions, including private cookie-file modes, are preserved.

umbrelOS runs the installed package's old `pre-update` hook before copying new
files. A newly added hook cannot fix this first update. The export step must run
**before** clicking Update. The initializer lives under `hooks/`, which umbrelOS
copies before starting the new Compose stack. It is invoked explicitly by the
init service, not by the automatic update-hook mechanism.

## Storage that must be backed up

| State | Existing runtime location | Candidate runtime location |
| --- | --- | --- |
| Media files | `/data/downloads` | unchanged |
| Legacy history | `/data/vidbee/vidbee.db` | unchanged, read by `migrate-history` |
| Current queue | `/data/downloads/.vidbee/task-queue.db` | imported into `/data/downloads/.vidbee/vidbee.db` |
| RSS state | `/data/downloads/.vidbee/subscriptions.db` | unchanged |
| Settings and uploads | `/app/apps/api/.data` in old container | `/app/.data`, mounted from `${APP_DATA_DIR}/data` |

The host media bind remains `${UMBREL_ROOT}/data/storage/downloads/vidbee`.
umbrelOS 2.0 translates that legacy prefix to its current Downloads directory.
Use the running container's inspected `Mounts` to identify the actual host paths;
do not assume that a data-root move left them under `/home/umbrel`.

The 2.1 upstream migration renames the old task queue to `task-queue.db.migrated`.
A rollback therefore needs both the app-data snapshot and the downloaded-media
directory's hidden `.vidbee` state. Downgrading only the image is insufficient.

## Export before the first update

Use a private backup destination on the host. First record the existing container
mounts and image digest, finish/pause active downloads, and stop the API container
without deleting it. Keep the Umbrel app installed. The helper requires a stopped
container so that the SQLite databases and any WAL files can be copied together.
It never starts, stops or removes a container itself.

```bash
docker stop denny-vidbee_api_1
```

Do not use the Umbrel Stop or Update actions, or `umbreld apps.stop`, before capture:
Umbrel can remove the container and its unmounted settings. Do not start it again
between the consistent backup and the update.

Run the reviewed helper from this checkout, using the inspected app-data bind
path as `--stage-settings-to`:

```bash
python3 denny-vidbee/tools/capture-legacy-data.py \
  --container denny-vidbee_api_1 \
  --output /YOUR-PRIVATE-BACKUP-DIRECTORY/vidbee-before-2.1 \
  --stage-settings-to /ACTUAL-VIDBEE-APP-DATA-DIRECTORY/data
```

The helper checks the Compose project/service labels, copies both possible
settings locations plus app database and queue directories, records SHA-256
hashes, and rejects symlinks or conflicting settings. It preserves an original
copy and prepares cookie/config references for `/app/.data`. Repeating the
command verifies the immutable snapshot and does not overwrite differing files.
It does not print cookies or settings contents. Separately back up the media
files themselves: the helper copies `.vidbee`, not the complete download tree.
Keep the old pinned web/API image references from the previous Compose file and
retain the corresponding images locally. For rollback, stop the new stack,
restore both the entire old app-data directory and the complete old VidBee
download directory (including hidden `.vidbee`), reinstate the old Compose file,
and restore the captured settings into the recreated legacy API container before
starting it. Test that procedure on a disposable copy before touching production.

Do not continue if the helper reports a conflict. After a successful export,
verify that the staged settings and uploaded files exist and keep the original
backup private. A freshly installed instance with no previous settings does not
need a legacy export. Existing installations still need a native upgrade test
before publication, even if the helper reports no `.data` directory.

## Authentication and platform checks

The reviewed 2.1 API does not provide its own login gate. The candidate enables
the Umbrel app-proxy authentication gate. This fixes an inherited setting; the
original PR did not introduce `PROXY_AUTH_ADD: "false"`. The web UI and RPC/SSE
traffic use the same origin. Neither the API nor web service exposes a host port.
An actual Umbrel login/session test remains required.

Both pinned 2.1 GHCR image indexes were fetched and their SHA-256 digests verified
on 2026-12-04. Each contains Linux amd64 and arm64 images, all with source revision
`14dcdaea9b75239f0f7cf0bd2cc22c1a06493bb2`. The release-tag diff changes only
desktop metadata/changelogs. The container architecture is therefore verified;
native startup and migration on either architecture are separate tests.

## Why 2.5.0 needs a separate migration

The 2.5-compatible Docker revision is
`438e4733ec557b8a8e529342f2bddb3d91c4a573`; the release tag differs only in desktop
files. Both published images support amd64/arm64. There are no `2.5.0` or `v2.5.0`
image tags; the registry uses `sha-…` tags and `latest`.

That API image introduces `VIDBEE_DATA_DIR=/data/vidbee`. Its runtime now opens
the unified database in that directory, while the old package's active queue
and RSS database live under `/data/downloads/.vidbee`. If the legacy history file
already exists at `/data/vidbee/vidbee.db`, the new path resolver selects it
instead of the active queue directory. The startup history migrator also still
defaults its intermediate task queue to the Downloads directory. An image-only
2.5 upgrade can consequently display missing queue/history/subscriptions.

The future migration must explicitly select and merge those stores, preserve
settings/uploads/model paths, test conflicting existing databases and repeated
starts, and retain a consistent rollback snapshot. These changes are not silently
included in this 2.1 candidate.

## Tests and limits

```bash
python3 -m unittest discover -s .github/tests/vidbee -p 'test_*.py' -v
pnpm install --dir .github/tests/vidbee --frozen-lockfile --ignore-scripts
node .github/tests/vidbee/source-regression.mjs /path/to/VidBee-git-checkout
```

The upstream checkout must contain the two full source revisions quoted above
for 1.3.14 and 2.1. The source tests execute the pinned production proxy with a
mock API/SSR renderer and the real upstream SQLite history/queue migration with
disposable data. Only logging is stubbed. They check RPC bodies/cookies/queries,
SSE, image bytes, static content, 502 errors, terminal-history import, existing
queued/paused records, a repeated migration, and SQLite integrity.

These are not full application/container tests. Before publication run both
amd64 and arm64 candidates through the real umbrelOS 2.0 app installer, upgrade
a copied legacy installation including root-owned files/settings/RSS, check
authentication, download a controlled fixture, restart, and test rollback.

## Evidence sources

- [Original PR #82](https://github.com/dennysubke/dennys-umbrel-app-store/pull/82)
- [Legacy API Dockerfile](https://github.com/nexmoe/VidBee/blob/8c7bb64d338d8f80b7c5fdb98132c6351e6d7abc/apps/api/Dockerfile)
- [Legacy settings storage](https://github.com/nexmoe/VidBee/blob/8c7bb64d338d8f80b7c5fdb98132c6351e6d7abc/apps/api/src/lib/web-settings-store.ts)
- [Candidate API Dockerfile](https://github.com/nexmoe/VidBee/blob/14dcdaea9b75239f0f7cf0bd2cc22c1a06493bb2/apps/api/Dockerfile)
- [Candidate queue paths](https://github.com/nexmoe/VidBee/blob/14dcdaea9b75239f0f7cf0bd2cc22c1a06493bb2/apps/api/src/lib/task-queue-host.ts)
- [Current upstream release](https://github.com/nexmoe/VidBee/releases/tag/v2.5.0)
- [Current upstream data-path resolution](https://github.com/nexmoe/VidBee/blob/438e4733ec557b8a8e529342f2bddb3d91c4a573/apps/api/src/lib/api-paths.ts)
- [Current upstream runtime database](https://github.com/nexmoe/VidBee/blob/438e4733ec557b8a8e529342f2bddb3d91c4a573/apps/api/src/lib/database.ts)
