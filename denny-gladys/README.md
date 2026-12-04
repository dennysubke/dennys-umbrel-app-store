# Gladys upgrade candidate — review of PR #80

A privacy-focused hub for smart home automation

This is a prepared candidate, not an approved release. Review date: 2026-12-04.

## Compared versions

| Source | Version |
| --- | --- |
| Store `master` at `b83a39ca05a673458e01ce48d0be9c4a053ca718` | 4.48.0 |
| geek1o PR #80 at `d1e036c19fb5a586ad540c0a80d1c45f988ad9a8` | 5.1.3 |
| Latest stable upstream release, published 2026-11-29 | 5.3.6 |
| Prepared package | 5.3.6 |

The upstream release API and tag were checked. The public Docker registry returned the
same SHA-256 index digest as this package, with native Linux amd64 and arm64 manifests.
The child manifests and their configuration blobs were also checked by digest and
architecture. The image config has no revision labels, so this is not a source-build
attestation.

## Corrections and retained limitations

The package removes the existing unscoped Watchtower service. Watchtower's default
selection includes all host containers, which conflicts with Umbrel-managed upgrades.
This defect already exists on `master`; PR #80 does not introduce it. On a normal
umbrelOS 2.0 update, Umbrel stops and removes services using the previous Compose file
before it copies the replacement file, including the old project Watchtower. An
unrelated manually installed Watchtower must not be deleted by this package.

The existing host path `/var/lib/gladysassistant` is deliberately retained. Changing
only the mount to a fresh app-data directory would present an empty installation and
hide the existing databases. This inherited path is outside Umbrel's app-data backup
scope; the release must not describe it as protected by an ordinary Umbrel app backup.
The new release notes make the required independent backup and restore explicit.

The host network, cgroup namespace, device mounts, Docker socket and port 9212 remain
unchanged. They follow Gladys's host-integrated design, but do not establish that
physical Zigbee, Bluetooth, Matter or other adapters work on every Umbrel machine.
Current upstream installation instructions additionally mount `/run/dbus:ro` for
Bluetooth/Matter BLE and system actions. This package has not added that access:
evaluate it with the actual supported hardware and umbrelOS system bus before enabling
those capabilities.

## Data migration and rollback gate

Upstream says v5 is compatible with v4, and startup runs the pending SQLite migrations
and initializes DuckDB. That statement does not promise downgrade compatibility.
The `v4.48.0..v5.3.6` source comparison contains 30 added SQLite migration files;
several migrations have empty `down` implementations. The DuckDB Node binding also
changes from `duckdb` to `@duckdb/node-api`. A fresh-install test alone is insufficient.

Before a real update:

1. Inspect the running image and mounts, rather than assuming that a manifest describes
   the complete live state. Record configured integrations and their auxiliary containers.
2. Stop Gladys and all Gladys-owned processes that write its data. Stop only those
   identified writers; never stop unrelated apps globally.
3. Make and verify a restorable copy of the complete `/var/lib/gladysassistant` directory,
   preserving ownership, permissions and all SQLite/DuckDB files, journals, integration
   state and backup subdirectories. Keep it separate from the working database.
4. Rehearse the upgrade with a copy. Check users and passwords, houses/rooms, devices,
   scenes, dashboards, historical values and integration configuration; then restart
   the same candidate and repeat the checks. The disposable fixture test below covers
   these core storage relationships, but cannot cover every real integration.
5. To roll back, stop the new version and restore the complete pre-upgrade data before
   starting the old pinned image. Do not start 4.48.0 against databases already written
   by 5.x.

A future move into `${APP_DATA_DIR}/data/gladys` needs its own tested storage migration.
The container destination can remain `/var/lib/gladysassistant`; Gladys resolves the
host bind source from Docker inspection. Test an atomic copy/activation, retries,
insufficient disk space and rollback, and account for auxiliary containers that still
bind the old host path. No automated storage relocation is included in this candidate.

## Tests and their limits

Run from the repository root:

```bash
python3 .github/tests/gladys/validate.py
python3 .github/tests/gladys/verify-images.py
bash .github/tests/gladys/upgrade.sh
```

`validate.py` requires PyYAML. It checks pinned/version-aligned packaging, absence of an
independent updater, continuity of the existing data mount and host port, and backup
instructions. `verify-images.py` checks live registry bytes and native configurations.

`upgrade.sh` requires a working Docker engine and PyYAML. It runs the actual 4.48.0
image's migrations, creates synthetic account/device/scene/dashboard data plus DuckDB
history, then runs the candidate migrations and verifies identity, password, relations,
stored dashboard content, history, SQLite integrity and idempotence over two starts.
It uses a newly allocated Docker volume, no network, no host devices and no Docker
socket. Run it on both amd64 and arm64. It does not install through Umbrel or start
hardware integrations.

In this review environment the five package tests and syntax checks passed, and the
registry verification passed. The Docker migration test was prepared and syntax-checked
but was **not run**, because no Docker engine is available. Actual umbrelOS installation,
HTTP startup, copied-data migration, restart/backup restore and hardware tests remain
release gates, not claimed successes.

## Primary sources

- [Original PR #80](https://github.com/dennysubke/dennys-umbrel-app-store/pull/80)
- [Latest-release API](https://api.github.com/repos/GladysAssistant/Gladys/releases/latest)
- [5.3.6 release](https://github.com/GladysAssistant/Gladys/releases/tag/v5.3.6)
- [v4/v5 compatibility statement](https://community.gladysassistant.com/t/gladys-assistant-5-est-disponible/10718?tl=en)
- [Official Docker Compose installation](https://gladysassistant.com/docs/installation/docker-compose/)
- [Watchtower container selection](https://containrrr.dev/watchtower/container-selection/)
- [Migration/source comparison](https://github.com/GladysAssistant/Gladys/compare/v4.48.0...v5.3.6)
- [Gladys startup migrations](https://github.com/GladysAssistant/Gladys/blob/v5.3.6/server/lib/index.js)
- [Gladys host bind resolution](https://github.com/GladysAssistant/Gladys/blob/v5.3.6/server/lib/system/system.getGladysBasePath.js)
- [umbrelOS 2.0 app lifecycle](https://github.com/getumbrel/umbrel/blob/2.0.0/packages/umbreld/source/modules/apps/app.ts)
