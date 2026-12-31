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
pull_checked mysql:8.0@sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b
pull_checked ghcr.io/whisper-money/whisper-money:1.0.2@sha256:2932d5705358963058e6c04236acf9c4d00e78b83bd7faee8fee2fdf411b692e
docker network create --internal studio
export MYSQL_ROOT_PASSWORD=$(openssl rand -hex 32) MYSQL_PASSWORD=$(openssl rand -hex 32) APP_KEY="base64:$(openssl rand -base64 32)"
export DB_PASSWORD="$MYSQL_PASSWORD"
docker run -d --name ledger --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e MYSQL_ROOT_PASSWORD -e MYSQL_PASSWORD -e MYSQL_USER=whisper -e MYSQL_DATABASE=whisper mysql:8.0@sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b
for i in {1..120}; do docker exec ledger mysqladmin ping -h127.0.0.1 --silent >/dev/null 2>&1 && break;sleep 1;done
docker exec ledger mysqladmin ping -h127.0.0.1 --silent >/dev/null 2>&1
docker run -d --name lab --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e APP_KEY -e DB_PASSWORD -e APP_URL=http://127.0.0.1:8080 -e APP_ENV=production -e APP_DEBUG=false -e TELEMETRY_ENABLED=false -e EMAIL_VERIFICATION_ENABLED=false -e LOG_LEVEL=error -e LOG_CHANNEL=stderr -e SESSION_DRIVER=database -e CACHE_STORE=database -e QUEUE_CONNECTION=database -e SERVER_PORT=8080 -e DB_CONNECTION=mysql -e DB_HOST=ledger -e DB_PORT=3306 -e DB_USERNAME=whisper -e DB_DATABASE=whisper -e REGISTRATION_ENABLED=true ghcr.io/whisper-money/whisper-money:1.0.2@sha256:2932d5705358963058e6c04236acf9c4d00e78b83bd7faee8fee2fdf411b692e
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for i in {1..120};do docker exec lab curl -fs http://127.0.0.1:8080/up -o /dev/null && break; [[ $(docker inspect -f '{{.State.Running}}' lab) == true ]] || break; sleep 1;done
if ! docker exec lab curl -fs http://127.0.0.1:8080/up -o /dev/null;then
 docker ps -a --format '{{.Names}} {{.Status}}'
 docker logs lab 2>&1 | grep -oiE 'permission denied|access denied|refused|migration|SQLSTATE|error|invalid|missing|no such file|not permitted|failed' | sort -u || true
 exit 1
fi
python3 .github/tests/whisper-money/browser.py http://127.0.0.1:8080 fresh "$ip"
