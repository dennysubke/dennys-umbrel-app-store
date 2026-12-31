set -eu
mkdir shots data
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
sudo chown 1000:1000 data
export APP_PASSWORD=$(openssl rand -hex 24)
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 1000:1000 -e APP_PASSWORD -e MULTI_USER=true -v "$PWD/data:/data" ghcr.io/pansalut/koffan:v2.21.0@sha256:ac47340c8e3c27bc69133603b79ea46a519c2ca9c464c913cfab06495b42a912
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/login" -o /dev/null
python .github/tests/koffan/browser.py "$url" fresh
