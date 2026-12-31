set -eu
mkdir shots stream config data
curl -fsS https://raw.githubusercontent.com/tphakala/birdnet-go/a0144167aeb771881b176a97b0c49fa8644e32f6/tawnyowl.wav -o stream/owl.wav
printf '%s  stream/owl.wav\n' b3f272d2f4cf5e71f48b4696a82d05eec5995c779ac53345d29b1d74de2c390a | sha256sum -c -
curl -fsS https://raw.githubusercontent.com/tphakala/birdnet-go/a0144167aeb771881b176a97b0c49fa8644e32f6/soundscape.wav -o stream/forest.wav
printf '%s  stream/forest.wav\n' df312b45bc82ce4c638c3e9e09d748702ea14a91ec29e4e8e0676d3e3e015fd7 | sha256sum -c -
cp .github/tests/birdnet-go/stream.py stream/
printf '%s\n' 'birdnet:
  latitude: 51.75
  longitude: -1.25
  overlap: 2.0
  threshold: 0.35
main:
  name: Woodland
realtime:
  audio:
    sources: []
  dashboard:
    thumbnails:
      recent: false
      summary: false
  daylightfilter:
    enabled: false
  interval: 8
  rtsp:
    streams:
    - name: Forest edge
      type: http
      url: http://forest:8000/owl.wav
  telemetry:
    enabled: false
  weather:
    provider: none
sentry:
  enabled: false
' > config/config.yaml
docker network create --internal isolated
trap 'docker rm -fv lab forest >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name forest --network isolated -v "$PWD/stream:/stream:ro" --user 1000:1000 --cap-drop ALL python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e python /stream/stream.py
docker run -d --name lab --network isolated --security-opt no-new-privileges -e BIRDNET_UID=1000 -e BIRDNET_GID=1000 -v "$PWD/config:/config" -v "$PWD/data:/data" ghcr.io/tphakala/birdnet-go:20261122@sha256:b1d332e82ca18ad5395d107421f30745a0d66a7a0e3a9b7be6b9c19ce5e70f0a
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
for i in {1..90};do
  if curl -fs "$url/health" -o /dev/null;then break;fi
  if [ "$(docker inspect -f '{{.State.Running}}' lab)" != true ];then docker logs lab 2>&1 | grep -Ei 'error|invalid|fail' | grep -Eo '([A-Za-z][A-Za-z0-9._-]* ){1,10}(failed|invalid|permission denied|not found|[Ee]rror)|invalid [a-zA-Z ]+' || true;exit 1;fi
  sleep 2
done
python .github/tests/birdnet-go/browser.py "$url" fresh
docker logs forest 2>&1 | grep -c 'GET /owl.wav' || true
