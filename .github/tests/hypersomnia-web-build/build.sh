#!/usr/bin/env bash
set -Eeuo pipefail

[[ ${HYPERSOMNIA_VERSION:?} == 4.5.0 ]]
[[ ${HYPERSOMNIA_UPSTREAM_COMMIT:?} == 6388105856a7d93d1b322f137c3a8a65bea76277 ]]
[[ $(uname -m) == x86_64 ]]
fixture=$(mktemp -d)
trap 'rm -rf "$fixture"' EXIT
mkdir -p build-evidence
cp denny-hypersomnia/hooks/build/{Dockerfile.web-source,patch-web.py,web-clock-regression.cpp} "$fixture/"
cp .github/tests/hypersomnia-web-build/verify-content.py "$fixture/"
docker build --platform linux/amd64 --progress plain --target artifacts \
  --build-arg BUILD_JOBS=2 --tag hypersomnia-web-release:test \
  --file "$fixture/Dockerfile.web-source" "$fixture" \
  2>&1 | tee build-evidence/build.log
