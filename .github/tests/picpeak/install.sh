set -eu
mkdir shots data
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
sudo chown 1001:1001 data
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 1001:1001 --log-driver none -v "$PWD/data:/data" ghcr.io/picpeak/picpeak/aio:3.212.8@sha256:942a151bf7d99b8ce3b610670637aed2dad3a344be7764deeecd2869f953cee5
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):3000
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/health" -o /dev/null
docker exec lab sh -c 'test "$(stat -c %a /data/db/SETUP_TOKEN)" = 600 && cat /data/db/SETUP_TOKEN' | python .github/tests/picpeak/browser.py "$url" fresh
