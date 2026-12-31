set -eu
mkdir shots data
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
sudo chown 1000:1000 data
export WAYSAKE_PASSWORD=$(openssl rand -hex 18)
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 1000:1000 -e WAYSAKE_PASSWORD -e WAYSAKE_PROFILES="Alex, Sam" -v "$PWD/data:/data" ghcr.io/mariusfaitducode/waysake:0.2.0@sha256:bfdccb62ba6aa0f87b95e18dbbda9b15cc9199e44d05146b66c935ceabb72a14
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8420
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/api/health" -o /dev/null
python .github/tests/waysake/browser.py "$url" fresh
