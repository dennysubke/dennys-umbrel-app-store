#!/usr/bin/env bash
set -Eeuo pipefail

image=${1:?Runtime image required}
version=${HYPERSOMNIA_VERSION:?}
architecture=${TARGET_ARCH:?}
case "$architecture" in amd64|arm64) ;; *) exit 1 ;; esac
fixture=$(mktemp -d)
container=$(docker create "$image")
cleanup() {
  docker rm "$container" >/dev/null 2>&1 || true
  rm -rf "$fixture"
}
trap cleanup EXIT
mkdir -p release-assets "$fixture/runtime"
docker cp "$container:/opt/hypersomnia/." "$fixture/runtime/"
test -x "$fixture/runtime/Hypersomnia"
test -f "$fixture/runtime/launch.py"
case "$architecture" in
  amd64) readelf -h "$fixture/runtime/Hypersomnia" | grep -q 'Advanced Micro Devices X86-64' ;;
  arm64) readelf -h "$fixture/runtime/Hypersomnia" | grep -q 'AArch64' ;;
esac
epoch=$(git show -s --format=%ct HEAD)
tar --sort=name --mtime="@$epoch" --owner=0 --group=0 --numeric-owner \
  -czf "release-assets/hypersomnia-server-$version-linux-$architecture.tar.gz" \
  -C "$fixture/runtime" .

if [[ $architecture == amd64 ]]; then
  mkdir -p "$fixture/source/upstream" "$fixture/source/integration"
  docker cp "$container:/usr/share/hypersomnia-source/Hypersomnia-4.5.0-container-source.tar.gz" "$fixture/upstream-source.tar.gz"
  tar -xzf "$fixture/upstream-source.tar.gz" --no-same-owner -C "$fixture/source/upstream"
  git archive HEAD denny-hypersomnia/hooks/build .github/tests/hypersomnia-build \
    .github/workflows/hypersomnia-build.yml | tar -xf - -C "$fixture/source/integration"
  cp "$fixture/source/upstream/LICENSE.md" "$fixture/source/LICENSE.md"
  python3 - "$fixture/source/BUILD-INFO.json" <<'PY'
import json, os, subprocess, sys
info = {
    "upstream_repository": "https://github.com/TeamHypersomnia/Hypersomnia",
    "upstream_commit": os.environ["HYPERSOMNIA_UPSTREAM_COMMIT"],
    "version": os.environ["HYPERSOMNIA_VERSION"],
    "integration_repository": os.environ.get("GITHUB_REPOSITORY", "dennysubke/dennys-umbrel-app-store"),
    "integration_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "build_recipe": "integration/denny-hypersomnia/hooks/build/Dockerfile.source",
    "runtime_base": "Ubuntu 24.04",
    "runtime_packages": ["ca-certificates", "libc++1-18", "libc++abi1-18", "libssl3t64", "python3"],
    "license": "AGPL-3.0; see upstream/LICENSE.md for asset and dependency terms",
}
with open(sys.argv[1], "w") as stream:
    json.dump(info, stream, indent=2)
    stream.write("\n")
PY
  tar --sort=name --mtime="@$epoch" --owner=0 --group=0 --numeric-owner \
    -czf "release-assets/hypersomnia-source-$version-umbrel.1.tar.gz" \
    -C "$fixture/source" .
fi

(
  cd release-assets
  for file in *.tar.gz; do sha256sum "$file" > "$file.sha256"; done
)
