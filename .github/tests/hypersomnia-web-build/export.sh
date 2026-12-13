#!/usr/bin/env bash
set -Eeuo pipefail

image=${1:-hypersomnia-web-release:test}
[[ ${HYPERSOMNIA_VERSION:?} == 4.5.0 ]]
[[ ${HYPERSOMNIA_RELEASE:?} == hypersomnia-web-4.5.0-2 ]]
fixture=$(mktemp -d)
container=$(docker create "$image")
cleanup() {
  docker rm "$container" >/dev/null 2>&1 || true
  rm -rf "$fixture"
}
trap cleanup EXIT
mkdir -p release-assets "$fixture/web" "$fixture/source/upstream" "$fixture/source/integration"
docker cp "$container:/web/." "$fixture/web/"
docker cp "$container:/source-info" "$fixture/source/toolchain"
tar -xzf "$fixture/source/toolchain/upstream-source.tar.gz" --no-same-owner -C "$fixture/source/upstream"
rm "$fixture/source/toolchain/upstream-source.tar.gz"
git archive HEAD denny-hypersomnia/hooks/build/Dockerfile.web-source \
  denny-hypersomnia/hooks/build/patch-web.py denny-hypersomnia/hooks/build/web-clock-regression.cpp \
  .github/tests/hypersomnia-web-build .github/workflows/hypersomnia-web-build.yml \
  | tar -xf - -C "$fixture/source/integration"
cp "$fixture/source/upstream/LICENSE.md" "$fixture/source/LICENSE.md"
python3 - "$fixture/web" "$fixture/source/BUILD-INFO.json" <<'PY'
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

web = Path(sys.argv[1])
expected = {"Hypersomnia.data", "Hypersomnia.js", "Hypersomnia.wasm", "assets/common.js", "assets/common.css", "assets/coi-serviceworker.js", "assets/favicon.ico"}
assert {str(path.relative_to(web)) for path in web.rglob("*") if path.is_file()} == expected
wasm = (web / "Hypersomnia.wasm").read_bytes()
assert wasm.startswith(b"\0asm\x01\0\0\0")
assert os.environ["HYPERSOMNIA_UPSTREAM_COMMIT"].encode() in wasm
assert b"4.5.0" in wasm
info = {
    "version": "4.5.0",
    "release": os.environ["HYPERSOMNIA_RELEASE"],
    "upstream_repository": "https://github.com/TeamHypersomnia/Hypersomnia",
    "upstream_commit": os.environ["HYPERSOMNIA_UPSTREAM_COMMIT"],
    "integration_repository": os.environ.get("GITHUB_REPOSITORY", "dennysubke/dennys-umbrel-app-store"),
    "integration_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "build_recipe": "integration/denny-hypersomnia/hooks/build/Dockerfile.web-source",
    "sdk_image": "emscripten/emsdk:3.1.64@sha256:8847dad4171ebc8a53d9ae5cda86a2546ef5b2e68834c14dc1ba2b2962e125cc",
    "sdk_source": "https://github.com/emscripten-core/emsdk/tree/3.1.64",
    "emscripten_source": "https://github.com/emscripten-core/emscripten/tree/3.1.64",
    "target": "WebAssembly, single-threaded WebGL2; architecture-independent browser files",
    "patch": "Synchronize game and Yojimbo clocks immediately before connect; preserve the five-second timeout; fix version-generator working directory",
    "content": "All runtime assets compiled/packaged from the pinned source; no official JS, WASM or data copied into output",
    "verification": ["Exact upstream source hashes and patch anchors", "All 2430 official asset paths exist in source; seven neon maps match", "Real netcode delayed-handshake regression and unchanged-timeout control", "Generated version and commit", "JavaScript syntax and WebAssembly module validation"],
    "web_sha256": {name: hashlib.sha256((web / name).read_bytes()).hexdigest() for name in sorted(expected)},
    "license": "AGPL-3.0; see upstream/LICENSE.md for asset and dependency terms",
}
Path(sys.argv[2]).write_text(json.dumps(info, indent=2) + "\n")
PY
epoch=$(git show -s --format=%ct HEAD)
tar --sort=name --mtime="@$epoch" --owner=0 --group=0 --numeric-owner \
  -czf release-assets/hypersomnia-web-4.5.0-umbrel.2.tar.gz -C "$fixture/web" .
tar --sort=name --mtime="@$epoch" --owner=0 --group=0 --numeric-owner \
  -czf release-assets/hypersomnia-web-source-4.5.0-umbrel.2.tar.gz -C "$fixture/source" .
cp "$fixture/source/BUILD-INFO.json" build-evidence/
cp "$fixture/source/toolchain/"{content-report.json,emcc-version.txt,hypersomnia_version.cpp,upstream.patch,SUBMODULES.txt} build-evidence/
(
  cd release-assets
  for file in *.tar.gz; do sha256sum "$file" > "$file.sha256"; done
  cat ./*.tar.gz.sha256 > SHA256SUMS
  sha256sum --check SHA256SUMS
)
