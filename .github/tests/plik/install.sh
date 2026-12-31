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
pull_checked rootgg/plik:1.5.2@sha256:cd18cd0a4e3de6534bc20320ff5b1a094d15f482a654e86cf2e9ade35b2d9697
docker network create --internal studio
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -v "$PWD/.github/tests/plik/plikd.cfg:/home/plik/server/plikd.cfg:ro" rootgg/plik:1.5.2@sha256:cd18cd0a4e3de6534bc20320ff5b1a094d15f482a654e86cf2e9ade35b2d9697
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..45};do curl -fs "http://$ip:8080/config" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:8080/config" -o /dev/null || { docker logs lab 2>&1 | grep -Eio 'permission denied|invalid|unknown|config|not found|fatal|error' | sort | uniq -c;exit 1; }
python3 .github/tests/plik/browser.py http://127.0.0.1:8080 fresh "$ip"
