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
pull_checked ghcr.io/seatsurfing/backend:1.152.0@sha256:f75a53818dcba74a1af8e686b73ac178cdcf508ec1d83dc29ea7a02fd4d9df0d
pull_checked postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
docker network create --internal studio
export POSTGRES_PASSWORD=$(openssl rand -hex 24) INIT_ORG_PASS=$(openssl rand -hex 12) CRYPT_KEY=$(openssl rand -hex 16)
docker run -d --name db --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e POSTGRES_PASSWORD -e POSTGRES_DB=seatsurfing postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for i in {1..60};do docker exec db pg_isready -h 127.0.0.1 -U postgres && break;sleep 1;done
export POSTGRES_URL="postgres://postgres:$POSTGRES_PASSWORD@db/seatsurfing?sslmode=disable"
docker run -d --name lab --network studio --cap-drop ALL --security-opt no-new-privileges -e INIT_ORG_PASS -e INIT_ORG_NAME='Tidepool Studio' -e CRYPT_KEY -e POSTGRES_URL -e FEATURE_FLAGS=BLOCK_PRIVATE_OUTBOUND ghcr.io/seatsurfing/backend:1.152.0@sha256:f75a53818dcba74a1af8e686b73ac178cdcf508ec1d83dc29ea7a02fd4d9df0d
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for i in {1..60};do curl -fs "http://$ip:8080/healthcheck" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:8080/healthcheck" -o /dev/null
python3 .github/tests/seatsurfing/browser.py http://127.0.0.1:8080 fresh "$ip"
