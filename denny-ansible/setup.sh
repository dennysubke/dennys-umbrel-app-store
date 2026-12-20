#!/bin/sh
set -eu
umask 077
package=$(CDPATH='' cd "$(dirname "$0")" && pwd)
release=20261215
version=3.13.18
arch=$(uname -m)
case "$arch" in
  x86_64) digest=ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7 ;;
  aarch64) digest=6ba18019c976442543df14609e3c8d32943a85dff417900cea3fc9290a61748d ;;
  *) echo "Unsupported CPU: $arch" >&2; exit 1 ;;
esac
lock=$(sha256sum "$package/requirements.lock" | cut -d' ' -f1)
stamp="$digest-$lock"
if [ -x python/bin/ansible-playbook ] && [ "$(cat ready 2>/dev/null || true)" = "$stamp" ]; then
  echo 'Ansible runtime is up to date.'
  exit 0
fi

# Rebuild only this disposable cache. Install at the final path so the
# absolute paths in pip-generated entry points also work in the editor.
test "$PWD" = /runtime
archive="cpython-$version%2B$release-$arch-unknown-linux-gnu-install_only_stripped.tar.gz"
curl --fail --silent --show-error --location --retry 4 --connect-timeout 20 --max-time 300 \
  --proto '=https' "https://github.com/astral-sh/python-build-standalone/releases/download/$release/$archive" -o python.tar.gz
printf '%s  python.tar.gz\n' "$digest" | sha256sum -c -
rm -f ready
rm -rf python
tar xzf python.tar.gz
rm python.tar.gz
./python/bin/python3 -Im pip --isolated --disable-pip-version-check install \
  --no-cache-dir --no-compile --no-warn-script-location --only-binary=:all: \
  --require-hashes --timeout 90 -r "$package/requirements.lock"
./python/bin/python3 -Im pip --disable-pip-version-check check
./python/bin/ansible-playbook --version
printf '%s\n' "$stamp" > ready
