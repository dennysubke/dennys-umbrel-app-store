#!/usr/bin/env bash
set -Eeuo pipefail

[[ ${GITHUB_REPOSITORY:?} == dennysubke/dennys-umbrel-app-store ]]
[[ ${GITHUB_REF:?} == refs/heads/build/hypersomnia-4.5.0 ]]
[[ ${HYPERSOMNIA_RELEASE:?} == hypersomnia-web-4.5.0-2 ]]
[[ ${HYPERSOMNIA_VERSION:?} == 4.5.0 ]]
[[ ${GITHUB_SHA:?} =~ ^[0-9a-f]{40}$ ]]
fixture=$(mktemp -d)
trap 'rm -rf "$fixture"' EXIT

# Never turn an authentication or network failure into permission to overwrite.
# An existing draft/tag also requires a new revision, not replacement of assets.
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
expected = {"hypersomnia-web-4.5.0-umbrel.2.tar.gz", "hypersomnia-web-source-4.5.0-umbrel.2.tar.gz"}
assert {path.name for path in root.iterdir()} == expected | {name + ".sha256" for name in expected} | {"SHA256SUMS"}
lines = []
for name in sorted(expected):
    path = root / name
    assert path.stat().st_size > 0
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    line = f"{digest}  {name}\n"
    assert (root / (name + ".sha256")).read_text() == line
    lines.append(line)
assert (root / "SHA256SUMS").read_text() == "".join(lines)
PY
cat > "$fixture/notes.md" <<EOF
Hypersomnia 4.5.0 browser client, Umbrel revision 2.

This compiles the browser client from pinned upstream source and fixes clock initialization before the first network handshake. Slow WebAssembly/atlas initialization no longer consumes the handshake deadline. The existing five-second timeout remains enforced.

- Emscripten 3.1.64, official SDK image pinned by digest.
- Single-threaded WebAssembly and WebGL2, shared by AMD64 and ARM64 installs.
- Complete corresponding patched source, submodules, exact patch/build scripts, generated version, asset verification report, and SDK references included.
- Real netcode regression reproduces the stale-clock failure, verifies connection with synchronized clocks, and verifies the unchanged timeout for an unresponsive server.
- Every runtime asset comes from the pinned source; all seven required neon maps are present. No official JavaScript or WebAssembly binary was reused.
- This release contains only browser artifacts. The native servers in hypersomnia-4.5.0-1 are unchanged.

Upstream source: https://github.com/TeamHypersomnia/Hypersomnia/tree/$HYPERSOMNIA_UPSTREAM_COMMIT

Integration source: https://github.com/$GITHUB_REPOSITORY/tree/$GITHUB_SHA

SHA256SUMS covers both archives. The browser archive retains the seven-file layout expected by the local Umbrel wrapper. Full LAN gameplay, two simultaneous players, persistence and restart are verified by the separate install workflow after these fixed checksums are integrated. This workflow never replaces an existing release, tag or asset.
EOF
gh release create "$HYPERSOMNIA_RELEASE" release-assets/* \
  --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" --draft \
  --title 'Hypersomnia 4.5.0 — Umbrel browser revision 2' --notes-file "$fixture/notes.md"
gh release view "$HYPERSOMNIA_RELEASE" --repo "$GITHUB_REPOSITORY" --json assets > "$fixture/assets.json"
python3 - "$fixture/assets.json" <<'PY'
import json
from pathlib import Path
import sys

actual = {asset["name"]: asset["size"] for asset in json.loads(Path(sys.argv[1]).read_text())["assets"]}
expected = {path.name: path.stat().st_size for path in Path("release-assets").iterdir()}
assert actual == expected, (actual, expected)
PY
gh release edit "$HYPERSOMNIA_RELEASE" --repo "$GITHUB_REPOSITORY" --draft=false --latest=false
