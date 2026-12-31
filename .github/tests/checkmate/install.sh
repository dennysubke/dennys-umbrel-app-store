set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab db; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/bluewave-labs/checkmate:v4.4.0@sha256:de55a2836efb55879c3011e1d6e8a28f14c43615b8d0cf72f8a3bb1fa685e198
pull_checked mongo:8.0.40@sha256:409c6c0c62512e19f2b24460e17d5114ed147d555ef4b782d72c902cb816c81c
docker network create --internal studio
run() { docker run -d --network studio --cap-drop ALL --security-opt no-new-privileges "$@"; }
run --name db --user 999:999 mongo:8.0.40@sha256:409c6c0c62512e19f2b24460e17d5114ed147d555ef4b782d72c902cb816c81c mongod --bind_ip_all
export JWT_SECRET=$(openssl rand -hex 32) SETUP_TOKEN=$(openssl rand -hex 32) ENCRYPTION_KEY=$(openssl rand -base64 32)
run --name lab --user 1000:1000 -e DB_CONNECTION_STRING=mongodb://db:27017/uptime_db -e CLIENT_HOST=http://127.0.0.1:52345 -e JWT_SECRET -e SETUP_TOKEN -e ENCRYPTION_KEY ghcr.io/bluewave-labs/checkmate:v4.4.0@sha256:de55a2836efb55879c3011e1d6e8a28f14c43615b8d0cf72f8a3bb1fa685e198
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:52345/api/v1/health" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:52345/api/v1/health" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; exit 1; }
unset ENCRYPTION_KEY JWT_SECRET
python3 .github/tests/checkmate/browser.py http://127.0.0.1:52345 fresh "$ip"
