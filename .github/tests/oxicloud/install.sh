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
pull_checked ghcr.io/atalayalabs/oxicloud:0.10.1@sha256:e51843bdb8967ca825bc9b14dd3a35519591b52d4f9beadedd86646129077cf6
pull_checked postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
docker network create --internal studio
export POSTGRES_PASSWORD=$(openssl rand -hex 32) LIBRARY_PASSWORD=$(openssl rand -hex 32) OXICLOUD_JWT_SECRET=$(openssl rand -hex 32)
docker run -d --name db --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e POSTGRES_PASSWORD -e POSTGRES_DB=oxicloud -e LIBRARY_PASSWORD -v "$PWD/.github/tests/oxicloud/init.sql:/docker-entrypoint-initdb.d/init.sql:ro" postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for n in {1..60};do docker exec db pg_isready -h 127.0.0.1 -U postgres -d oxicloud >/dev/null && break;sleep 1;done
docker exec db psql -U postgres -d oxicloud -Atc 'SELECT rolname FROM pg_roles' | grep -x library
export OXICLOUD_DB_CONNECTION_STRING="postgres://library:$LIBRARY_PASSWORD@db/oxicloud"
docker run -d --name lab --network studio --cap-drop ALL --user 1001:1001 --security-opt no-new-privileges -e OXICLOUD_DB_CONNECTION_STRING -e OXICLOUD_BASE_URL=http://127.0.0.1:8080 -e OXICLOUD_JWT_SECRET -e OXICLOUD_STORAGE_PATH=/app/storage -e OXICLOUD_STATIC_PATH=/app/static -e OXICLOUD_SERVER_HOST=0.0.0.0 -e OXICLOUD_SERVER_PORT=8086 -e OXICLOUD_COOKIE_SECURE=true --entrypoint /usr/local/bin/oxicloud ghcr.io/atalayalabs/oxicloud:0.10.1@sha256:e51843bdb8967ca825bc9b14dd3a35519591b52d4f9beadedd86646129077cf6
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:8086/health" -o /dev/null && break;test "$(docker inspect -f '{{.State.Running}}' lab)" = true || break;sleep 1;done
if ! curl -fs "http://$ip:8086/health" -o /dev/null;then
  docker logs lab 2>&1 | grep -Eio 'permission denied|extension|ownership|error|migration|authentication failed|read.only|OXICLOUD_[A-Z_]+|connection refused|not found|panic|invalid configuration|no such file' | sort | uniq -c || true
  exit 1
fi
python3 .github/tests/oxicloud/browser.py http://127.0.0.1:8080 fresh "$ip"
