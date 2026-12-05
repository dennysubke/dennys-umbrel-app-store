#!/usr/bin/env bash
set -euo pipefail
umask 077
host() { docker exec puter-host "$@"; }
umbrel() { host umbreld client "$@"; }
state="$RUNNER_TEMP/puter"
repo="$state/repositories/umbrel-apps.git"
mkdir -p "$repo"
for i in {1..100}; do umbrel user.exists.query >/dev/null 2>&1 && break; sleep 2; done
umbrel user.register.mutate --name Puter --password disposable-puter-host >/dev/null
if [[ $1 == upgrade ]]; then
  baseline=de6c76f86268f65fe81e03f5c5a9727795f8bd95
  git fetch -q --depth=1 origin "$baseline"
  git archive "$baseline" denny-puter umbrel-app-store.yml | tar -xf - -C "$repo"
  # A working 2.5.1 installation has a database engine. Repair just the old
  # fixture so the real old container can create accounts and file contents.
  config="$repo/denny-puter/config/config.json"
  jq '. + {env:"dev", nginx_mode:true, protocol:"http", services:{database:{engine:"sqlite",path:"puter-database.sqlite"},thumbnails:{engine:"purejs"},"file-cache":{path:"./file-cache"}}}' "$config" > "$config.tmp"
  mv "$config.tmp" "$config"
else
  cp -r denny-puter umbrel-app-store.yml "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Puter'
npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..30}; do [[ -s "$state/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$state/url")" >/dev/null
umbrel apps.install.mutate --appId denny-puter
if [[ $1 == upgrade ]]; then
  data=$(host docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/puter"}}{{.Source}}{{end}}{{end}}' denny-puter_web_1)
  [[ -n $data ]]
  for i in {1..100}; do
    if host test -s "$data/puter-database.sqlite" && host sh -c 'test -n "$(ls -A "$1"/storage 2>/dev/null)"' sh "$data"; then break; fi
    sleep 2
  done
  host test -s "$data/puter-database.sqlite"
  umbrel apps.stop.mutate --appId denny-puter
  # Managed app data is mounted inside umbrelOS. Read it in that mount namespace.
  host cat "$data/puter-database.sqlite" > "$state/legacy.sqlite"
  python3 - "$state" <<'PYTHON'
import json, pathlib, sqlite3, sys
state = pathlib.Path(sys.argv[1])
with sqlite3.connect(state / 'legacy.sqlite') as db:
    owner, password = db.execute("SELECT user_id,value FROM kv WHERE kkey='tmp_password'").fetchone()
    (state / 'previous-password').write_text(json.loads(password))
    db.execute("INSERT INTO kv(user_id,app,kkey_hash,kkey,value) VALUES (?,'global',12345,'previous-setting',?)", (owner, json.dumps({'enabled': True})))
PYTHON
  docker exec -i puter-host sh -c 'cat > "$1"' sh "$data/puter-database.sqlite" < "$state/legacy.sqlite"
  old_digest=$(host sha256sum "$data/puter-database.sqlite")
  git -C "$repo" rm -qr denny-puter
  cp -r denny-puter "$repo/"
  git -C "$repo" add denny-puter
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Update Puter'
  umbrel appStore.removeRepository.mutate --url "$(cat "$state/url")" >/dev/null
  umbrel appStore.addRepository.mutate --url "$(cat "$state/url")" >/dev/null
  umbrel apps.update.mutate --appId denny-puter
  [[ $(host sha256sum "$data/puter-database.sqlite") == "$old_digest" ]]
fi
umbrel apps.details.query --appId denny-puter > "$state/details"
jq -e '.requiresHttps and .port == 4100 and .credentials.username == "admin"' "$state/details" >/dev/null
export PUTER_TEST_PASSWORD PUTER_TEST_ORIGIN
PUTER_TEST_PASSWORD=$(jq -er '.credentials.password | select(length >= 16)' "$state/details")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
PUTER_TEST_ORIGIN="https://$domain:4100"
check_desktop() {
  for i in {1..100}; do
    if curl -kfsS --max-time 4 "$PUTER_TEST_ORIGIN/healthcheck" 2>/dev/null | jq -e '.ok == true' >/dev/null; then
      python3 .github/tests/puter/browser.py "$1"
      return
    fi
    sleep 2
  done
  return 1
}
if [[ $1 == upgrade ]]; then
  PUTER_TEST_PASSWORD=$(cat "$state/previous-password")
  check_desktop legacy
fi
check_desktop write
umbrel apps.stop.mutate --appId denny-puter
umbrel apps.start.mutate --appId denny-puter
check_desktop read
