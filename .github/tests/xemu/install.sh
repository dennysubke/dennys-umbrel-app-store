set -euo pipefail
docker run -d --name desktop -p 127.0.0.1:39101:3000 --shm-size=1g --security-opt no-new-privileges:true -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC -e HARDEN_DESKTOP=true -e DISABLE_DRI=true -e SELKIES_ENCODER=jpeg -e SELKIES_FRAMERATE=20 -e SELKIES_COMMAND_ENABLED=false -e SELKIES_WEBCAM_ENABLED=false -e SELKIES_GAMEPAD_ENABLED=false ghcr.io/linuxserver/xemu:v0.8.134-ls101@sha256:8c2d763a1c7bec79e1bf64518ea64c7661ba4920741f9a2c28e1064640a2b2e9
trap 'docker rm -fv desktop' EXIT
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://127.0.0.1:39101/ >/dev/null
python .github/tests/xemu/browser.py
docker exec desktop sh -c 'find /config -name xemu.toml -exec grep -HE "welcome|fullscreen|scale|renderer|memory|ram|mem_limit" {} \; ; find /opt/xemu -name xemu -type f -exec sha256sum {} \;'
docker exec -u abc desktop sh -c 'timeout 6 /opt/xemu/AppRun -version 2>&1 | head -6' || true