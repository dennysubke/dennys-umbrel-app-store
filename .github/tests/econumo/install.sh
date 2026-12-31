set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab ledger; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/econumo/econumo:v1.10.0@sha256:93f9912a63b137567141c1e13ed036d35d9127156e4085126eb4988450a8560f
pull_checked nginx:1.30.9-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce
docker network create --internal studio
docker run -d --name ledger --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,size=32m --tmpfs /app/var/db:rw,noexec,nosuid,uid=1000,gid=1000,size=64m -e PORT=8181 -e DATABASE_URL=sqlite:///app/var/db/db.sqlite -e ECONUMO_ALLOW_REGISTRATION=true -e ECONUMO_CURRENCY_UPDATE_INTERVAL=0 -e ECONUMO_ALLOW_CUSTOM_API=false -e ECONUMO_IMPORT_SIMPLEFIN=false ghcr.io/econumo/econumo:v1.10.0@sha256:93f9912a63b137567141c1e13ed036d35d9127156e4085126eb4988450a8560f
docker run -d --name lab --network studio --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m -v "$PWD/.github/tests/econumo/nginx.conf:/etc/nginx/nginx.conf:ro" --entrypoint nginx nginx:1.30.9-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce -g 'daemon off;'
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for i in {1..60};do curl -fs "http://$ip:8080/health" -o /dev/null && break;sleep 1;done
if ! curl -fs "http://$ip:8080/health" -o /dev/null;then
 docker ps -a --format '{{.Names}} {{.Status}}'
 docker logs ledger 2>&1 | grep -oiE 'permission denied|ECONUMO_[A-Z_]+|error|invalid|missing|sqlite|readonly|no such file' | sort -u || true
 exit 1
fi
python3 .github/tests/econumo/browser.py http://127.0.0.1:8080 fresh "$ip"
