# Overleaf review and migration plan

Review date: 2026-12-04. Repository baseline: `b83a39ca05a673458e01ce48d0be9c4a053ca718`.
Candidate derived from [PR #81](https://github.com/dennysubke/dennys-umbrel-app-store/pull/81).

## Release status

This is a **local review candidate, not a production-ready upgrade approval**.
The main branch contains Overleaf 4.2.8; PR #81 proposes 4.2.9. The current
official release is 6.3.4 (2026-11-18). Version 4.2.9 is the final patch of the
4.2 line, which is listed as end of life. MongoDB 4.4 is also end of life.
The official MongoDB compatibility table recommends MongoDB 5.0 for Overleaf
4.2; retaining 4.4 is a legacy compatibility choice and must not be described
as a currently supported upstream stack.

The registry check found that the pinned Community Edition 4.2.8 and 4.2.9
images have **identical sets of all 79 filesystem layers**, in identical order,
and identical `rootfs.diff_ids`. Their runtime environment and entrypoint are
also identical; the image config only drops an unused `OnBuild: null` field.
Consequently this CE image-reference update supplies no new application code,
security fixes or migration code. The upstream 4.2.9 note about SAML dependency
updates must not be presented as a verified security improvement for this CE
image. Startup/recovery and the new package initializer still need testing.

The prepared patch retains the database images and all three existing data
paths. It pins the replica initializer to the exact MongoDB server image,
initializes an empty replica set only, and waits for a writable PRIMARY before
Overleaf starts. Existing replica sets are never reconfigured. The script is
under `hooks/`, which umbrelOS 2.0 copies before starting updated containers.

## Architectures and umbrelOS 2.0

Registry responses and their SHA-256 values were checked on the review date:

| Component | Pinned digest | Native Linux architectures |
| --- | --- | --- |
| Overleaf 4.2.8 | `sha256:904776b0e0722ba4f44e5397cba33bfe9584488c74c0aa7accce96a2477b2761` | amd64 |
| Overleaf 4.2.9 | `sha256:d6f75a80484ecb44cfcc7b38c34d0259d8cc49eed9f767b6caf8588e7a53fc1a` | amd64 |
| MongoDB 4.4 | `sha256:52c42cbab240b3c5b1748582cc13ef46d521ddacae002bbbda645cebed270ec0` | amd64, arm64 |
| Redis 6.2 | `sha256:5610a8ffeaf386ecc7b6c8f070662a7a9d01bc7eafe237152a7d16e05b84afc9` | amd64, arm64, additional architectures |

The entire application is **amd64-only** because the web image has no ARM64
variant. `platform: linux/amd64` documents the image requirement; it does not
make an ARM device a supported native installation. The current official
Overleaf 6.3.4 image also lists amd64 and an attestation entry, not an ARM64
application image. MongoDB/Redis supporting ARM64 does not change this limit.

The Umbrel proxy hostname and manifest port remain `denny-overleaf_web_1:80`
and `8063`. MongoDB and Redis publish no host ports. Compose parsing and the
initializer unit tests cannot demonstrate that the application runs correctly
inside umbrelOS 2.0.

The 5.5.7 and 6.0.1 release notes describe compilation fixes for recent
Docker/runc versions. Therefore a successful HTTP response from 4.2.9 is
insufficient: an actual project must compile successfully on the target
umbrelOS 2.0 runtime. No Docker daemon or real Umbrel machine was available
for this review, so that acceptance gate remains open.

## Patch-upgrade acceptance test: 4.2.8 to 4.2.9

Use an isolated amd64 umbrelOS 2.0 test instance with copied data, never the
production data directory. Record the OS, Docker and runc versions.

1. Start the existing 4.2.8 package. Create an account and a project containing
   UTF-8 LaTeX source, a binary image and a bibliography. Make at least two
   edits so the test has project history; compile and download the PDF.
2. Record user/project IDs, source and binary hashes, history entries and
   project sharing/access. Flush the history queues and take a consistent
   backup of **all three** directories: `data/sharelatex`, `data/mongo` and
   `data/redis`. Check that restoring the backup recreates the project.
3. Perform the update through Umbrel's app update path with the candidate
   package. This must copy `hooks/init-replica.js` before container startup.
   Check that the initializer exits successfully, the replica configuration
   is unchanged and MongoDB reports a PRIMARY.
4. Sign in, open the existing project and history, compare source/binary
   hashes, download a project ZIP, and compile a PDF using the web editor.
   Verify that the PDF contains the expected text and embedded image.
5. Restart the app, repeat project/history checks, edit the project and compile
   again. No additional admin account or replacement data directory should
   appear. A separate fresh-install run must also complete `/launchpad`.
6. If any step fails, collect logs and restore the complete backup with its
   original images. Merely changing the image tag back is not a safe rollback.

The executed automated checks cover package invariants, the initializer's
decision logic and live registry manifests. A real MongoDB restart test and a
synthetic project upgrade/CLSI compilation test are also prepared under
`.github/tests/overleaf/`, but could not run without a Docker daemon. The latter
checks UTF-8 source and PNG hashes, Mongo metadata, Redis state, real PDF content
and embedded images before/after 4.2.8 → 4.2.9 and after a web restart. These
checks do **not** substitute for the full Umbrel/browser/history test above.

## Separate path to current Overleaf 6.3.4

Do not change the web image directly from 4.2 to 6.3.4 and do not point a newer
MongoDB major directly at the existing 4.4 data directory.

1. Validate the real CPU before planning MongoDB 5.0+: x86_64 requires AVX and
   the supported microarchitecture; ARM64 additionally requires ARMv8.2-A or
   later. Overleaf's official image still restricts this package to amd64.
   On CPUs without AVX, an alternative database host or different supported
   deployment is required before this migration can proceed.
2. Take and restore-test a consistent backup. Bring the current Overleaf
   major to its final patch, then follow the next major's migration steps.
3. Upgrade MongoDB one major at a time: **4.4 → 5.0 → 6.0 → 7.0 → 8.0**.
   Use the appropriate MongoDB release instructions and feature compatibility
   version at every stage. Validate data and create a rollback point at each
   stage. Select exact images/digests only after validating their requirements
   against the target Umbrel kernel; do not assume any `mongo:8` image is safe.
4. Move through the latest 5.5 patch (5.5.8 in the reviewed release notes).
   Overleaf 5 replaces `SHARELATEX_*` variables with `OVERLEAF_*` and the
   `/var/lib/sharelatex` container mount with `/var/lib/overleaf`; keep the
   **existing host data directory** so users do not get an empty installation.
5. Perform the documented binary-file migration in 5.5, including history
   queue flushing, backfill/report checks and migration levels. Confirm all
   active and soft-deleted projects have migrated before advancing to 6.x.
6. For 6.x, complete MongoDB 8.0 and Redis ≥7.4 prerequisites. Before starting
   6.2 or newer, create a persistent `OVERLEAF_INVITE_TOKEN_SECRET` of at least
   16 characters, kept stable across restarts/upgrades. Apply the full current
   release notes and repeat the end-to-end project tests above.

None of these major-version migrations is automated by this patch. A verified
backup restore, not an image downgrade, is the rollback mechanism.

## Sources

- [Overleaf 4.x release notes](https://docs.overleaf.com/on-premises/release-notes/release-notes-4.x.x)
- [Overleaf release support table](https://docs.overleaf.com/on-premises/release-notes)
- [Overleaf 5.x release notes](https://docs.overleaf.com/on-premises/release-notes/release-notes-5.x.x)
- [Overleaf 6.x release notes](https://docs.overleaf.com/on-premises/release-notes/release-notes-6.x.x)
- [Upgrading your deployment](https://docs.overleaf.com/on-premises/maintenance/upgrading-your-deployment)
- [MongoDB version compatibility and upgrades](https://docs.overleaf.com/on-premises/maintenance/updating-mongodb)
- [Binary-file migration](https://docs.overleaf.com/on-premises/release-notes/release-notes-5.x.x/binary-files-migration)
- [MongoDB CPU requirements](https://www.mongodb.com/docs/manual/administration/production-notes/)
