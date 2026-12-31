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
pull_checked certimate/certimate:v0.4.43@sha256:aa4566396c6323b9fda18235b5cccc73c48428baa2e3b343a04a8d16093f150b
docker network create --internal studio
export CERTIMATE_ADMIN_PASSWORD
CERTIMATE_ADMIN_PASSWORD=$(openssl rand -hex 24)
docker run -d --name lab --network studio --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --tmpfs /app/pb_data:uid=1000,gid=1000 -e CERTIMATE_ADMIN_USERNAME=owner@example.org -e CERTIMATE_ADMIN_PASSWORD certimate/certimate:v0.4.43@sha256:aa4566396c6323b9fda18235b5cccc73c48428baa2e3b343a04a8d16093f150b
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:8090/api/health" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:8090/api/health" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; exit 1; }
python3 .github/tests/certimate/browser.py http://127.0.0.1:8090 fresh "$ip"
