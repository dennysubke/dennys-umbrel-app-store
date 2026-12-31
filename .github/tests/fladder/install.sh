set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab cinema >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/donutware/fladder-rootless:v0.12.1@sha256:19d7165b7531fdc808ace7bdbf7a2656a01007544bf2801439b005f113b1cb49
pull_checked jellyfin/jellyfin:12.4@sha256:fea863d0cd9ec445985d9c75fc6ed64e38a1d2766cf0c250a33d553f4fc1b771
mkdir -p "$fixture/media" "$fixture/jelly" "$fixture/cache"
python3 .github/tests/fladder/draw.py "$fixture/media"
chmod -R a+rX "$fixture/media"
sudo chown -R 1000:1000 "$fixture/media" "$fixture/jelly" "$fixture/cache"
docker run --rm --network none --user 1000:1000 --cap-drop ALL --entrypoint /bin/sh -v "$fixture/media:/media" jellyfin/jellyfin:12.4@sha256:fea863d0cd9ec445985d9c75fc6ed64e38a1d2766cf0c250a33d553f4fc1b771 -ec '
/usr/lib/jellyfin-ffmpeg/ffmpeg -v error -f lavfi -i testsrc2=size=480x270:rate=15 -t 25 -c:v libx264 -preset ultrafast -pix_fmt yuv420p -movflags +faststart /media/video.mp4
for d in /media/*/;do name=${d%/}; cp /media/video.mp4 "$d${name##*/}.mp4";done
rm /media/video.mp4'
docker run -d --name cinema --dns 127.0.0.1 -p 127.0.0.1:18096:8096 --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -v "$fixture/media:/media:ro" -v "$fixture/jelly:/config" -v "$fixture/cache:/cache" jellyfin/jellyfin:12.4@sha256:fea863d0cd9ec445985d9c75fc6ed64e38a1d2766cf0c250a33d553f4fc1b771
stable=0
for n in {1..100}; do
  if curl --max-time 4 -fs http://127.0.0.1:18096/System/Info/Public | jq -e '.StartupWizardCompleted == false and (.Version|length>0)' >/dev/null && curl --max-time 4 -fs http://127.0.0.1:18096/Startup/Configuration | jq -e 'type=="object"' >/dev/null; then
    stable=$((stable+1)); if [[ $stable -ge 3 ]];then break;fi
  else
    stable=0
    [[ $(docker inspect -f '{{.State.Running}}' cinema) == true ]] || break
  fi
  sleep 1
done
if [[ $stable -lt 3 ]];then
  docker inspect -f '{{.State.Status}} {{.State.ExitCode}}' cinema
  docker logs cinema 2>&1 | grep -Ei 'error|exception|denied|fatal' | grep -Eiv 'key|auth|token|password|http|cookie|secret' | tail -6 | cut -c1-160 || true
  exit 1
fi
docker run -d --name lab --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:18888:8080 --entrypoint /bin/sh ghcr.io/donutware/fladder-rootless:v0.12.1@sha256:19d7165b7531fdc808ace7bdbf7a2656a01007544bf2801439b005f113b1cb49 -ec 'cd /usr/share/nginx/html
grep -Fq '"'"'canvasKitBaseUrl:"/canvaskit/"'"'"' flutter_bootstrap.js || sed -i '"'"'s|_flutter.loader.load({|_flutter.loader.load({config:{canvasKitBaseUrl:"/canvaskit/"},|'"'"' flutter_bootstrap.js
grep -Fq '"'"'canvasKitBaseUrl:"/canvaskit/"'"'"' flutter_bootstrap.js
exec /docker-entrypoint.sh'
url=http://127.0.0.1:18888
for n in {1..60};do curl -fs "$url/version.json" -o /dev/null && break;sleep 1;done
curl -fs "$url/version.json" | jq -e '.version=="0.12.1"'
python3 .github/tests/fladder/browser.py "$url" fresh
