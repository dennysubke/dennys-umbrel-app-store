#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Open Archiver check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openarchiver
container=${app}_web_1
fixture="$RUNNER_TEMP/openarchiver"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openarchiver-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^0-9])8990([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-openarchiver/*' | grep -v 'sha256:'; then
  echo "Port 8990 is already referenced by another package" >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Open Archiver'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-openarchiver-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8990' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n openarchiver-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg origin "https://$domain:8990" '.[0] |
        .State.Health.Status == "healthy" and .Config.User == "1000:1000" and
        (.Config.Env | index("ORIGIN=" + $origin) != null and index("APP_URL=" + $origin) != null)' >/dev/null &&
        web node -e 'fetch(process.env.TIKA_URL + "/version").then(r=>r.text()).then(s=>process.exit(s.includes("Apache Tika 4.")?0:1))' 2>/dev/null; then
      return 0
    fi
    sleep 3
  done
  return 1
}

for phase in install restart; do
  ready
  host docker network inspect "${app}_backend" "${app}_extraction" | jq -e 'all(.[]; .Internal)' >/dev/null
  for part in web postgres valkey meilisearch tika; do
    host docker inspect "${app}_${part}_1" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.Mounts | all(.Source | endswith("docker.sock") | not))' >/dev/null
    [[ $(host docker exec "${app}_${part}_1" uname -m) == "$(uname -m)" ]]
  done
  host docker exec "${app}_postgres_1" psql -U postgres -d openarchiver -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='archiver'" | grep -qx f
  web node -e '
    const keys = ["ENCRYPTION_KEY","STORAGE_ENCRYPTION_KEY"].map(name=>process.env[name]);
    if(new Set(keys).size !== 2 || !keys.every(key=>/^[0-9a-f]{64}$/i.test(key))) process.exit(1)'
  python3 .github/tests/openarchiver/browser.py "$domain" "$phase"
  # Check the on-disk archive, not the database or full-text search index.
  web node -e '
    const fs = require("node:fs"), path = require("node:path"), root = process.env.STORAGE_LOCAL_ROOT_PATH;
    const files = fs.readdirSync(root,{recursive:true}).map(f=>path.join(root,f)).filter(f=>fs.statSync(f).isFile() && !f.endsWith(".gitkeep"));
    if (!files.length || !files.every(f=>fs.readFileSync(f).toString("ascii",0,15)==="oa_enc_idf_v1::")) process.exit(1)'
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Open Archiver on $(uname -m)"
