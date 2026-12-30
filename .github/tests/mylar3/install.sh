set -euo pipefail
docker network create --internal panels
trap 'docker rm -fv shelves;docker network rm panels' EXIT
docker run -d --name shelves --network panels -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC --security-opt no-new-privileges:true ghcr.io/linuxserver/mylar3:v0.11.0-ls286@sha256:14edec2bf3f3ee2c074452f64fc40926666d0474b3d9b30e860b5616eeaf5bb8
IP=$(docker inspect -f '{{.NetworkSettings.Networks.panels.IPAddress}}' shelves)
export BASE="http://$IP:8090"
curl -fs --max-time 8 --retry 30 --retry-delay 2 --retry-all-errors "$BASE/" >/dev/null
python .github/tests/mylar3/browser.py
