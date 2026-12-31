set -eu
mkdir shots data
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --read-only -e PORT=8080 biosmarcel/scribble.rs:v0.9.15@sha256:eadcb7bf7a18d111a4e9dce05e5639cab375b83f7e878313746c39eb33397588
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
curl --retry 8 --retry-connrefused --retry-max-time 85 -fsS "$url/" -o /dev/null
python .github/tests/scribble-rs/browser.py "$url" fresh
