set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab db cache; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked heyform/community-edition:v3.0.8@sha256:695ad2a1dbe756a2592c674a61c9b06cecedee8b04bf0b9c9f7594aaca22818f
pull_checked mongo:8.0.40@sha256:409c6c0c62512e19f2b24460e17d5114ed147d555ef4b782d72c902cb816c81c
pull_checked valkey/valkey:9.2.2-alpine@sha256:63acba13b60aa26caba528dd1db935fc635607daf043cd49f76162187059784c
docker network create --internal studio
run() { docker run -d --network studio --cap-drop ALL --security-opt no-new-privileges "$@"; }
run --name db --user 999:999 mongo:8.0.40@sha256:409c6c0c62512e19f2b24460e17d5114ed147d555ef4b782d72c902cb816c81c mongod --bind_ip_all
run --name cache --user 999:999 valkey/valkey:9.2.2-alpine@sha256:63acba13b60aa26caba528dd1db935fc635607daf043cd49f76162187059784c valkey-server --appendonly yes
mkdir upload
sudo chown 1000:1000 upload
export SESSION_KEY=$(openssl rand -hex 32) FORM_ENCRYPTION_KEY=$(openssl rand -hex 32)
run --name lab --user 1000:1000 -v "$PWD/upload:/app/packages/server/static/upload" -e NODE_ENV=production -e SESSION_KEY -e FORM_ENCRYPTION_KEY -e VERIFY_USER_EMAIL=false -e ENABLE_GOOGLE_FONTS=false -e APP_HOMEPAGE_URL=http://localhost:9157 -e REDIS_HOST=cache -e MONGO_URI=mongodb://db:27017/heyform heyform/community-edition:v3.0.8@sha256:695ad2a1dbe756a2592c674a61c9b06cecedee8b04bf0b9c9f7594aaca22818f
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:9157/health/ready" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:9157/health/ready" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; exit 1; }
python3 .github/tests/heyform/browser.py http://localhost:9157 fresh "$ip"
