#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-zulip
fixture="$RUNNER_TEMP/zulip-ci"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec zulip-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Zulip --password disposable-zulip-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Zulip'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8958 and .credentials.username == "admin@zulip.local" and (.credentials.password | length > 0)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8958"
ca="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
request() { curl --noproxy "*" --cacert "$ca" --max-time 30 -sS "$@"; }
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export ZULIP_TEST_DIR="$fixture" ZULIP_TEST_ORIGIN="$origin"
web() { host docker exec denny-zulip_web_1 "$@"; }
ready() {
  local name attempt
  for attempt in {1..120}; do
    if [[ "$(web curl -s -o /dev/null -w '%{http_code}' http://localhost/health || true)" == 200 ]] &&
        request -f "$origin/login/" -o "$fixture/login.html" 2>/dev/null; then break; fi
    sleep 4
  done
  request -f "$origin/login/" -o "$fixture/login.html"
  grep -q 'Umbrel' "$fixture/login.html"
  for name in database rabbitmq redis memcached web; do
    host docker inspect "denny-zulip_${name}_1" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged == false) and
      (.NetworkSettings.Networks | keys | all(startswith("denny-zulip_"))) and
      (.HostConfig.PortBindings // {} | length == 0)' >/dev/null
  done
  [[ "$(web uname -m)" == "$(uname -m)" ]]
  host docker exec -i denny-zulip_web_1 su zulip -c '/home/zulip/deployments/current/manage.py shell' <<'PYTHON'
from zerver.models import Realm, UserProfile
realm = Realm.objects.get(string_id="")
assert realm.invite_required
assert UserProfile.objects.get(realm=realm, is_bot=False).is_realm_owner
PYTHON
}
ready
python3 .github/tests/zulip/chat.py install
host docker exec -i denny-zulip_web_1 su zulip -c '/home/zulip/deployments/current/manage.py shell' <<'PYTHON'
from zerver.models import UserProfile
owner = UserProfile.objects.get(realm__string_id="", is_bot=False)
owner.set_password("Changed-Only-In-Zulip-8958")
owner.save()
PYTHON
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
python3 .github/tests/zulip/chat.py restart
