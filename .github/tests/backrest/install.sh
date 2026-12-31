set -eu
mkdir shots
docker network create --internal isolated
trap 'docker rm -f lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name lab --network isolated --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /work:uid=1000,gid=1000,mode=0700 -e HOME=/work -e BACKREST_CONFIG=/work/config.json -e BACKREST_DATA=/work/data -e BACKREST_RESTIC_COMMAND=/bin/restic -e BACKREST_PORT=0.0.0.0:9898 --entrypoint /backrest garethgeorge/backrest:v1.15.1@sha256:6336dc6ec7d0daf4a2256235b1191e548d2d4d93bbd038e92fbb912822a37e5d
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):9898
curl --retry 8 --retry-connrefused --retry-max-time 55 -fsS "$url/readyz" -o /dev/null
docker exec lab sh -ec 'mkdir -p /work/Studio /work/Fieldnotes; for file in Maps Sketches Photographs Survey; do dd if=/dev/urandom of=/work/Studio/$file.bin bs=1M count=3 2>/dev/null; done; date >/work/Fieldnotes/Journal.txt'
python .github/tests/backrest/browser.py "$url"
