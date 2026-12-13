#!/bin/sh
set -eu
version=7.1.7
case "$(dpkg --print-architecture)" in
  amd64) arch=x86_64; sha=0ad9e5a8240c0317dc8751bca1eae41ebcae37bfbfe002f691bb1bdab60082f1 ;;
  arm64) arch=aarch64; sha=826c18eb972149841eb6b210f76e08c0d02134803d445eb46828166c4c937a76 ;;
  *) echo "Unsupported SimpleX Chat architecture" >&2; exit 1 ;;
esac

cd /runtime
if [ -x client/bin/simplex ] && [ "$(cat client/.release 2>/dev/null)" = "$sha" ]; then
  echo "Using cached SimpleX Chat $version ($arch)"
  exit 0
fi

# Stage on the same filesystem. A failed transfer must leave the previous version intact.
rm -rf .installing
mkdir .installing
trap 'rm -rf .installing' EXIT
echo "Installing SimpleX Chat $version ($arch)"
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
  --retry 4 --retry-delay 4 --connect-timeout 20 --max-time 600 \
  "https://github.com/simplex-chat/simplex-chat/releases/download/v$version/simplex-desktop-ubuntu-24_04-$arch.deb" \
  -o .installing/simplex.deb
printf '%s  %s\n' "$sha" .installing/simplex.deb | sha256sum -c -
dpkg-deb -x .installing/simplex.deb .installing/root
next=.installing/root/opt/simplex
test -x "$next/bin/simplex"
printf '%s\n' "$sha" > "$next/.release"
if [ -d client ]; then mv client .installing/old; fi
mv "$next" client
