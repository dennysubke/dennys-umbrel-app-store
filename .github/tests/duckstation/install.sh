set -euo pipefail
docker run -d --name desktop -p 127.0.0.1:39101:3000 --shm-size=1g --security-opt no-new-privileges:true -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC -e HARDEN_DESKTOP=true -e DISABLE_DRI=true -e SELKIES_ENCODER=jpeg -e SELKIES_FRAMERATE=20 -e SELKIES_COMMAND_ENABLED=false -e SELKIES_WEBCAM_ENABLED=false -e SELKIES_GAMEPAD_ENABLED=false ghcr.io/linuxserver/duckstation:latest-ls94@sha256:703d2251e7ed8f14333130effce4e81b5b97ef1e8236c50023e5fdb548d58ecc
trap 'docker rm -fv desktop' EXIT
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://127.0.0.1:39101/ >/dev/null
docker exec -u abc desktop sh -c 'timeout 8 /opt/duckstation/AppRun -version 2>&1 | head -5' || true
python .github/tests/duckstation/browser.py
docker exec desktop sh -c 'find /opt/duckstation -name "duckstation*" -type f -size +4M -exec sha256sum {} \;'

docker exec desktop sh -c 'find /config -name settings.ini -exec grep -HE "SetupWizardIncomplete|SettingsVersion" {} \;'
