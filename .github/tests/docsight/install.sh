set -eu
mkdir shots data backup
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop NET_RAW -e UPDATE_CHECK_ENABLED=false -v "$PWD/data:/data" -v "$PWD/backup:/backup" ghcr.io/itsdnns/docsight:v2026-12-16.1@sha256:0e22b8d471806452a46717048b192b5b873417479d544534896f48c6a3d6a9ea
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8765
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/health" -o /dev/null
python .github/tests/docsight/browser.py "$url" fresh
