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
pull_checked ghcr.io/b310-digital/teammapper:v0.4.4-8@sha256:a6140761fc648f2acbb87daea83ab2bf5eb1b098c8f97aae77602242aaaca06b
pull_checked postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
docker network create --internal studio
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
docker run -d --name db --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e POSTGRES_PASSWORD -e POSTGRES_DB=teammapper -e TEAMMAPPER_PASSWORD="$POSTGRES_PASSWORD" -v "$PWD/.github/tests/teammapper/init.sql:/docker-entrypoint-initdb.d/init.sql:ro" postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -e MODE=PROD -e POSTGRES_QUERY_TIMEOUT=100000 -e POSTGRES_STATEMENT_TIMEOUT=100000 -e POSTGRES_SSL_REJECT_UNAUTHORIZED=true -e POSTGRES_DATABASE=teammapper -e POSTGRES_HOST=db -e POSTGRES_PORT=5432 -e POSTGRES_USER=teammapper -e POSTGRES_PASSWORD -e POSTGRES_SSL=false -e DELETE_AFTER_DAYS=3650 -e FEATURE_PICTOGRAMS=false -e FEATURE_ARROWS=true ghcr.io/b310-digital/teammapper:v0.4.4-8@sha256:a6140761fc648f2acbb87daea83ab2bf5eb1b098c8f97aae77602242aaaca06b
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab):3000
for n in {1..70};do curl -fs "$url/" -o /dev/null && break;sleep 1;done
if ! curl -fs "$url/" -o /dev/null; then
  docker ps -a --format '{{.Names}} {{.Status}}'
  docker logs lab 2>&1 | grep -oE 'missing env\.[A-Z_]+|EACCES|ECONNREFUSED|QueryFailedError|MODULE_NOT_FOUND|permission denied|authentication failed|Database not ready' | sort -u || true
  exit 1
fi
python3 .github/tests/teammapper/browser.py "$url" fresh
