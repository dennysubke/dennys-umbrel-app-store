#!/usr/bin/env bash
set -Eeuo pipefail

[[ ${GITHUB_REPOSITORY:?} == dennysubke/dennys-umbrel-app-store ]]
[[ ${GITHUB_REF:?} == refs/heads/build/hypersomnia-4.5.0 ]]
[[ ${HYPERSOMNIA_RELEASE:?} == hypersomnia-4.5.0-1 ]]
[[ ${HYPERSOMNIA_VERSION:?} == 4.5.0 ]]
[[ ${GITHUB_SHA:?} =~ ^[0-9a-f]{40}$ ]]
fixture=$(mktemp -d)
trap 'rm -rf "$fixture"' EXIT

# A retry must never replace a published tag, release, or asset. Non-404 API
# errors also stop publication rather than being mistaken for an absent release.
assert_absent() {
  local endpoint=$1
  if gh api --include "$endpoint" > "$fixture/response" 2> "$fixture/error"; then
    echo "Refusing to overwrite an existing release or tag: $endpoint" >&2
    return 1
  fi
  if ! head -n 1 "$fixture/response" | grep -Eq '^HTTP/[^ ]+ 404([[:space:]]|$)'; then
    cat "$fixture/error" >&2
    return 1
  fi
}
assert_absent "repos/$GITHUB_REPOSITORY/releases/tags/$HYPERSOMNIA_RELEASE"
assert_absent "repos/$GITHUB_REPOSITORY/git/ref/tags/$HYPERSOMNIA_RELEASE"

python3 - <<'PY'
import hashlib
from pathlib import Path

root = Path("release-assets")
expected = {
    "hypersomnia-server-4.5.0-linux-amd64.tar.gz",
    "hypersomnia-server-4.5.0-linux-arm64.tar.gz",
    "hypersomnia-web-4.5.0.tar.gz",
    "hypersomnia-source-4.5.0-umbrel.1.tar.gz",
}
assert {path.name for path in root.glob("*.tar.gz")} == expected
assert {path.name for path in root.iterdir()} == expected | {name + ".sha256" for name in expected}
lines = []
for name in sorted(expected):
    path = root / name
    assert path.stat().st_size > 0
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    line = f"{digest}  {name}\n"
    assert (root / (name + ".sha256")).read_text() == line
    lines.append(line)
(root / "SHA256SUMS").write_text("".join(lines))
PY

cat > "$fixture/notes.md" <<EOF
Hypersomnia 4.5.0 runtime assets for the Umbrel community package.

- Native Linux AMD64 and ARM64 servers, built and tested separately.
- Official browser files verified against the committed SHA-256 manifest.
- Private master/server startup, registration, and restart checks passed on both architectures.
- Corresponding source includes the patched upstream tree, submodules, build recipe, launcher and integration source.

Upstream source: https://github.com/TeamHypersomnia/Hypersomnia/tree/$HYPERSOMNIA_UPSTREAM_COMMIT

Integration source: https://github.com/$GITHUB_REPOSITORY/tree/$GITHUB_SHA

Runtime archives contain the contents of /opt/hypersomnia. They require the runtime packages documented in the source archive and Dockerfile.source. SHA256SUMS covers every archive. This workflow never replaces a tag or existing release asset; revisions use a new release name.
EOF

# Keep the release in draft until every expected asset is attached and verified.
gh release create "$HYPERSOMNIA_RELEASE" release-assets/* \
  --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" --draft \
  --title 'Hypersomnia 4.5.0 — Umbrel runtime 1' --notes-file "$fixture/notes.md"
gh release view "$HYPERSOMNIA_RELEASE" --repo "$GITHUB_REPOSITORY" \
  --json assets > "$fixture/assets.json"
python3 - "$fixture/assets.json" <<'PY'
import json
from pathlib import Path
import sys

actual = {asset["name"]: asset["size"] for asset in json.loads(Path(sys.argv[1]).read_text())["assets"]}
expected = {path.name: path.stat().st_size for path in Path("release-assets").iterdir()}
assert actual == expected, (actual, expected)
PY
gh release edit "$HYPERSOMNIA_RELEASE" --repo "$GITHUB_REPOSITORY" --draft=false --latest=false
