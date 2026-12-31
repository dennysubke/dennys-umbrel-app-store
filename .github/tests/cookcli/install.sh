set -eu
mkdir shots data
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
sudo chown 1000:1000 data
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 1000:1000 -e COOK_CONFIG_DIR=/config -v "$PWD/data:/config" ghcr.io/cooklang/cookcli:0.45.0@sha256:27797c145a81700ec2978994caf9e122669a70b6eac4e0b31e3c925ca10a839e
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):9080
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/" -o /dev/null
python .github/tests/cookcli/browser.py "$url" fresh
