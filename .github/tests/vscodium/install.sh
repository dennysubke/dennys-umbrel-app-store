set -euo pipefail
docker run -d --name display --network none --security-opt no-new-privileges:true --shm-size=1g -e PUID=1000 -e PGID=1000 -e HARDEN_DESKTOP=true -e DISABLE_DRI=true --entrypoint /bin/sh ghcr.io/linuxserver/vscodium:1.143.17232-ls305@sha256:6339feda3cebfbf794350949a94e3b5aa7e3abeffef3d91daa1314374512ac8c -ec 'set -eu
printf '"'"'%s\n'"'"' '"'"'#!/bin/sh'"'"' '"'"'exec dbus-launch /usr/share/codium/bin/codium --ozone-platform=wayland "$@"'"'"' > /usr/bin/codium
printf '"'"'%s\n'"'"' '"'"'#!/bin/sh'"'"' '"'"'exit 1'"'"' > /usr/bin/chromium
exec /init'
trap 'docker rm -fv display' EXIT
cd .github/tests/vscodium
if ! python3 browser.py; then
  docker logs display 2>&1 | python3 scenario.py
  docker exec display dpkg-query -W codium
  exit 1
fi
