set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked svenstaro/miniserve:0.35.0-alpine@sha256:00e0919f6e09679541872d68e2172542a73181a95c2d180690d00589c497a59b
docker network create --internal studio
mkdir -p share/{'Field notes','Coastal walks','Trail maps','North coast','Camera rolls'}
for f in 'Coast guard stations' 'Packing list' 'West coast timetable' 'Coastal survey' 'Departure board' 'Coast to coast route' 'Ferry crossings';do printf '%s\n' "$f" 'Bring a compass and check local tide times.' > "share/$f.txt";done
for f in 'Tide pools' 'Sand dunes' 'Salt marsh' 'Curlew sightings' 'Rocky shores' 'Estuary' 'Migrating geese' 'Grey seals' 'Puffin count';do printf '%s,%s\n' observation,count "$f" "$RANDOM" > "share/Field notes/$f.csv";done
chmod -R a+rX share
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --read-only --security-opt no-new-privileges -v "$PWD/share:/share:ro" svenstaro/miniserve:0.35.0-alpine@sha256:00e0919f6e09679541872d68e2172542a73181a95c2d180690d00589c497a59b --port 8080 --no-symlinks --title Miniserve --header 'Content-Security-Policy:sandbox allow-same-origin allow-forms allow-downloads; default-src '"'"'none'"'"'; style-src '"'"'self'"'"' '"'"'unsafe-inline'"'"'; img-src '"'"'self'"'"' data:; form-action '"'"'self'"'"'; base-uri '"'"'none'"'"'' --header X-Content-Type-Options:nosniff --header Cache-Control:no-store --hide-theme-selector /share
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..45};do curl -fs "http://$ip:8080/__miniserve_internal/healthcheck" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:8080/__miniserve_internal/healthcheck" -o /dev/null || { docker logs lab 2>&1 | grep -Eio 'permission denied|invalid|unknown|config|not found|fatal|error' | sort | uniq -c;exit 1; }
docker exec lab wget -qO- http://127.0.0.1:8080/__miniserve_internal/healthcheck | grep -qx OK
python3 .github/tests/miniserve/browser.py "http://$ip:8080" fresh
