#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Gogs check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-gogs
container=${app}_web_1
fixture="$RUNNER_TEMP/gogs"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec gogs-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^0-9])(8968|12268)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-gogs/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Gogs'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-gogs-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8968' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n gogs-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings | keys == ["2222/tcp"]) and
  (.NetworkSettings.Networks | keys == ["denny-gogs_forge"]) and
  (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not)) and
  any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/data/gogs")))' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web /app/gogs/gogs --version | grep -F '0.14.4'
password=$(jq -er '.credentials | select(.username == "umbrel") | .password | select(length >= 32)' "$fixture/details.json")
ssh-keygen -q -t ed25519 -N '' -f "$fixture/id"
printf '[%s]:12268 ' "$domain" > "$fixture/known_hosts"
web cat /data/gogs/data/ssh/gogs.ed25519.pub >> "$fixture/known_hosts"

export GIT_SSL_CAINFO="$NODE_EXTRA_CA_CERTS"
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$fixture/known_hosts -o IdentitiesOnly=yes -i $fixture/id"
export GIT_TERMINAL_PROMPT=0
printf '%s' "$password" | python3 .github/tests/gogs/check.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
printf '%s' "$password" | python3 .github/tests/gogs/check.py "$domain" restart
echo "Verified Gogs on $(uname -m)"
