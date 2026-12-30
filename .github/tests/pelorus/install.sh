set -euo pipefail
printf '#!/bin/sh\nexit 1\n' > blocked; chmod 755 blocked
docker run -v "$PWD/blocked:/usr/local/bin/wrapped-chrome:ro" -d --name desktop -p 127.0.0.1:39101:3000 --shm-size=1g --security-opt no-new-privileges:true -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC -e HARDEN_DESKTOP=true -e DISABLE_DRI=true -e SELKIES_ENCODER=jpeg -e SELKIES_FRAMERATE=20 -e SELKIES_COMMAND_ENABLED=false -e SELKIES_WEBCAM_ENABLED=false -e SELKIES_GAMEPAD_ENABLED=false ghcr.io/linuxserver/pelorus:c3f2e6ce-ls28@sha256:79257e468267beb52658c0ff6846b3cfdaa144d9c759dcfe3ba6b9b8705942e4
trap 'docker rm -fv desktop' EXIT
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://127.0.0.1:39101/ >/dev/null
docker exec -u abc desktop sh -c 'test -x /usr/local/bin/wrapped-chrome && ! /usr/local/bin/wrapped-chrome'
docker exec desktop sh -c 'command -v selkies; ls /usr/share/selkies; ls /run/user; ls /config; cat /build_version' || true
python .github/tests/pelorus/browser.py
