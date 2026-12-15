#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Supabase test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-supabase
mode=$1
database=db
state="$RUNNER_TEMP/supabase"
repo="$state/repositories/umbrel-apps.git"
tests=.github/tests/supabase
mkdir -p "$repo" "$state/screens"
host() { docker exec supabase-host "$@"; }
umbrel() { timeout --kill-after=5s 1100 docker exec supabase-host umbreld client "$@"; }
db() { host docker exec "${app}_${database}_1" psql -X -U postgres -d postgres -v ON_ERROR_STOP=1 -Atqc "$1"; }
commit_fixture() {
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
ready() {
  local name attempt
  for name in "$@"; do
    for attempt in {1..75}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "${app}_${name}_1" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    [[ $(host docker inspect -f '{{.State.Health.Status}}' "${app}_${name}_1") == healthy ]]
    echo "$name is healthy"
  done
}

if git grep -nE '(^|[^[:alnum:]])53000([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' ':!denny-supabase/*'; then exit 1; fi
cp umbrel-app-store.yml "$repo/"
if [[ $mode == upgrade ]]; then
  base=00a5261aff8941747bffff451018ad4accd62879
  git fetch -q --depth=1 https://github.com/dennysubke/dennys-umbrel-app-store.git "$base"
  git archive "$base" "$app" | tar -xf - -C "$repo"
  # Run the old stateful services in isolation. Keep the old login, Docker
  # socket integration and port-publishing analytics service out of the fixture.
  yq -i '.services |= pick(["db", "app_proxy", "auth", "rest", "realtime", "storage", "imgproxy", "supavisor"]) |
    del(.services.db.depends_on) | del(.services.app_proxy.depends_on) | del(.services[].depends_on.analytics) |
    .services.app_proxy.environment.PROXY_AUTH_ADD = "true" |
    .services.auth.environment.GOTRUE_MAILER_AUTOCONFIRM = "true" |
    .services[].networks = ["fixture"] | .networks.fixture.internal = true' "$repo/$app/docker-compose.yml"
  # Give this disposable project a working pair of keys instead of the
  # mismatched sample tokens. These credentials exist only on the test host.
  (
    export EXPORTS_APP_ID=$app EXPORTS_APP_DIR="$repo/$app" EXPORTS_APP_DATA_DIR="$repo/$app/data"
    derive_entropy() { openssl rand -hex 32; }
    source "$app/exports.sh"
    printf '\nexport JWT_SECRET=%s ANON_KEY=%s SERVICE_ROLE_KEY=%s POSTGRES_PASSWORD=%s\n' \
      "$APP_SUPABASE_JWT" "$APP_SUPABASE_ANON" "$APP_SUPABASE_SERVICE" "$APP_SUPABASE_DB" >> "$repo/$app/exports.sh"
    printf '%s' "$APP_SUPABASE_ANON" > "$state/previous-key"
  )
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
commit_fixture "Install $app"
npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..100}; do
  if [[ -s $state/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
printf %s "$password" > "$state/login"
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
url=$(cat "$state/url")
umbrel appStore.addRepository.mutate --url "$url" >/dev/null
umbrel apps.install.mutate --appId "$app"
if [[ $mode == upgrade ]]; then
  ready db auth realtime storage supavisor
  docker exec -i supabase-host docker exec -i "${app}_storage_1" node - < "$tests/previous.cjs"
  db "create table public.previous_project (value text); insert into public.previous_project values ('kept'); select vault.create_secret('vault check', 'migration');"
  old=$(host docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Source}}{{end}}{{end}}' "${app}_db_1")
  [[ $old == */volumes/db/data ]]
  legacy=${old%/db/data}
  host sh -c 'mkdir -p "$1/functions/demo"; echo "Deno.serve(() => new Response(\"Preserved function\"))" > "$1/functions/demo/index.ts"' sh "$legacy"
  umbrel apps.stop.mutate --appId "$app"
  checksum=$(host sha256sum "$old/global/pg_control")
  git -C "$repo" rm -qr "$app"
  cp -r "$app" "$repo/"
  commit_fixture 'Upgrade Supabase'
  umbrel appStore.removeRepository.mutate --url "$url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$url" >/dev/null
  database=db15
  umbrel apps.update.mutate --appId "$app"
fi
umbrel apps.details.query --appId "$app" > "$state/details"
jq -e '.requiresHttps and .port == 53000 and .credentials.username == "supabase" and (.credentials.password|length >= 16)' "$state/details" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
export NODE_EXTRA_CA_CERTS="$state/ca.crt"
services=("$database" meta rest auth studio gateway storage imgproxy realtime functions supavisor)
ready "${services[@]}"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
for service in "${services[@]}" prepare; do
  name="${app}_${service}_1"
  host docker inspect "$name" | jq -e '.[0] | (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and all(.Mounts[]; (.Source | endswith("docker.sock") | not))
    and (.NetworkSettings.Networks | has("umbrel_main_network") | not)' >/dev/null
  image=$(host docker inspect "$name" --format '{{.Image}}')
  [[ $(host docker image inspect "$image" --format '{{.Architecture}}') == "$arch" ]]
done
verify_database() {
  if [[ $mode == upgrade ]]; then
    [[ $(db 'show server_version_num') == 15* ]]
    [[ $(db 'select value from public.previous_project') == kept ]]
    [[ $(db "select decrypted_secret from vault.decrypted_secrets where name='migration'") == "vault check" ]]
    [[ $(host sha256sum "$old/global/pg_control") == "$checksum" ]]
    host docker exec "${app}_studio_1" grep -q 'Preserved function' /app/edge-functions/demo/index.ts
  else
    [[ $(db 'show server_version_num') == 17* ]]
  fi
}
verify_database
db "$(cat "$tests/example.sql")"
db "select 'public.sessions_list'::regclass::oid" > "$state/oid"
for stage in first restart; do
  if [[ $stage == restart ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ready "${services[@]}"
    verify_database
  fi
  host docker inspect "${app}_studio_1" | jq '.[0].Config.Env | map(select(startswith("SUPABASE_")))' > "$state/env"
  python3 "$tests/project.py" "$domain" "$state" "$mode" "$stage"
done
echo "Verified Supabase $mode on $arch"
