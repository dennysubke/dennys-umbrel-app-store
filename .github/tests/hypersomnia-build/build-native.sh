#!/usr/bin/env bash
set -Eeuo pipefail

case "${TARGET_ARCH:?}" in
  amd64) [[ $(uname -m) == x86_64 ]] ;;
  arm64) [[ $(uname -m) == aarch64 ]] ;;
  *) echo "Unsupported native architecture" >&2; exit 1 ;;
esac

g++ -std=c++20 -Wall -Wextra -Werror -I denny-hypersomnia/hooks/build \
  denny-hypersomnia/hooks/build/candidate-test.cpp -o "${RUNNER_TEMP:-/tmp}/hypersomnia-candidate-test"
"${RUNNER_TEMP:-/tmp}/hypersomnia-candidate-test"

docker build --pull --progress plain --target runtime \
  --build-arg BUILD_JOBS=2 \
  --build-arg "HYPERSOMNIA_VERSION=${HYPERSOMNIA_VERSION:?}" \
  --build-arg "HYPERSOMNIA_COMMIT=${HYPERSOMNIA_UPSTREAM_COMMIT:?}" \
  --file denny-hypersomnia/hooks/build/Dockerfile.source \
  --tag hypersomnia-release:test denny-hypersomnia/hooks/build
[[ $(docker image inspect --format '{{.Architecture}}' hypersomnia-release:test) == "$TARGET_ARCH" ]]
