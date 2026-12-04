# Overleaf regression checks

Run from the repository root:

```sh
python3 .github/tests/overleaf/validate.py
node --test .github/tests/overleaf/init-replica.test.mjs
bash -n .github/tests/overleaf/mongo-runtime.sh
node --check .github/tests/overleaf/compile-probe.cjs
bash -n .github/tests/overleaf/upgrade-runtime.sh
```

Python requires PyYAML. These checks cover digest/version consistency, unchanged
persistent paths and proxy port, startup ordering, the initializer's fresh and
existing database paths, failure behavior and bounded PRIMARY waiting. The
JavaScript tests execute the real initializer with MongoDB API fakes.

When a Docker daemon is available, this additional integration test creates an
isolated network, MongoDB container and disposable data volume. It checks a
fresh initialization, repeated initialization, database restart, unchanged
replica config and persistence of a seeded record, then removes only its own
test resources:

```sh
bash .github/tests/overleaf/mongo-runtime.sh
```

The comparison preserves the complete replica configuration and identity,
including `version`, member settings and `replicaSetId`. MongoDB's election
`term` must remain unchanged after repeated initialization and must increase
after a database restart. Comparing the complete `rs.conf()` byte-for-byte
across a restart is incorrect because MongoDB updates that election metadata
when it becomes PRIMARY again.

The Docker integration test has **not** run in the current review environment.

## Registry and architecture verification

```sh
python3 .github/tests/overleaf/verify-images.py --output /tmp/overleaf-images.json
```

This fetches manifests and configuration blobs, verifies their SHA-256 values,
checks that the web images support amd64 and that the pinned MongoDB/Redis
images support amd64 and arm64. It also compares the old/new web image layers.
It uses no registry credentials and does not download the application layers.

## Real application compile/upgrade gate

On an amd64 Docker host with Compose, PyYAML and pypdf:

```sh
bash .github/tests/overleaf/upgrade-runtime.sh
```

The test starts the pinned 4.2.8 web image in a disposable Compose project,
seeds UTF-8 LaTeX source, a binary PNG, matching MongoDB metadata and Redis
state, then invokes the application's **real CLSI HTTP compilation service**.
It downloads and parses the generated PDF to verify both the text and embedded
image. It then recreates containers with the 4.2.9 candidate and the same three
named volumes, verifies all hashes/state, and forces a new compile. It repeats
the checks after restarting the web service. Only its own temporary volumes
and network are removed. Set `OVERLEAF_TEST_OUTPUT_DIR` to preserve the PDFs
and Docker version information for CI artifacts.

The synthetic 4.2.8 baseline uses the corrected replica initializer to keep
fixture creation reliable. This does not claim to reproduce the original
package's startup race. The unit/Compose regression checks cover that change.

The API is derived from the exact `MONOREPO_REVISION` embedded in the pinned
image history, `06a4989b4417f2fbc3d5d4d2e9fad7cea8863620`:

- [CLSI routes](https://github.com/overleaf/overleaf/blob/06a4989b4417f2fbc3d5d4d2e9fad7cea8863620/services/clsi/app.js)
- [Compile request parser](https://github.com/overleaf/overleaf/blob/06a4989b4417f2fbc3d5d4d2e9fad7cea8863620/services/clsi/app/js/RequestParser.js)
- [Official compile test client](https://github.com/overleaf/overleaf/blob/06a4989b4417f2fbc3d5d4d2e9fad7cea8863620/services/clsi/test/acceptance/js/helpers/Client.js)
- [Binary resource fetching](https://github.com/overleaf/overleaf/blob/06a4989b4417f2fbc3d5d4d2e9fad7cea8863620/services/clsi/app/js/UrlFetcher.js)

This runtime test is **prepared and syntax-checked, not executed** in the
current review environment because no Docker daemon is available. It exercises
synthetic project data and the real compile service; it does not exercise
browser authentication, real user/project collections, sharing or project
history. Running it on a generic Docker host is also not a full umbrelOS 2.0
installation/update test. Follow `denny-overleaf/UPGRADE.md` before release.
