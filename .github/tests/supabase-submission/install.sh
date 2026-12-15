#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Supabase test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=supabase
mode=fresh
database=db
state="$RUNNER_TEMP/supabase"
repo="$state/repositories/umbrel-apps.git"
tests=.github/tests/supabase-submission
mkdir -p "$repo" "$state/screens"
host() { docker exec supabase-host "$@"; }
umbrel() { timeout --kill-after=5s 600 docker exec supabase-host umbreld client "$@"; }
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

if git -C candidate grep -nE '(^|[^0-9])53001([^0-9]|$)' -- '*/umbrel-app.yml' '*/docker-compose.yml' '*/exports.sh' ':!supabase/*'; then exit 1; fi
cp -r "candidate/$app" "$repo/"
printf 'id: supabase\nname: Supabase review\n' > "$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
commit_fixture "Install $app"
npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..60}; do
  if [[ -s $state/url ]] && timeout --kill-after=3s 8 docker exec supabase-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
echo "Registering the disposable test host"
password=$(openssl rand -hex 18)
printf %s "$password" > "$state/login"
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
url=$(cat "$state/url")
umbrel appStore.addRepository.mutate --url "$url" >/dev/null
echo 'Installing the proposed Supabase package'
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$state/details"
jq -e '.requiresHttps and .port == 53001 and .credentials.username == "supabase" and (.credentials.password|length >= 16)' "$state/details" >/dev/null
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
umbrel apps.list.query | jq -e 'map(select(.id=="supabase"))[0] | .version=="0.8.6" and (.environment.exposed|length)==9' >/dev/null
echo "Checked the version and nine owner-configurable settings"
db "select vault.create_secret('vault check', 'integration')" >/dev/null
verify_database() {
  [[ $(db 'show server_version_num') == 17* ]]
  [[ $(db "select decrypted_secret from vault.decrypted_secrets where name='integration'") == "vault check" ]]
}
verify_database
db "$(cat .github/tests/supabase/example.sql)"
db "select 'public.sessions_list'::regclass::oid" > "$state/oid"
for stage in first settings restart; do
  if [[ $stage == settings ]]; then
    echo 'Changing the Auth redirect URL through Umbrel'
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"GOTRUE_SITE_URL","value":"https://client.example.com"}]' >/dev/null
    for attempt in {1..100}; do
      if host docker inspect "${app}_auth_1" 2>/dev/null | jq -e '.[0].Config.Env | index("GOTRUE_SITE_URL=https://client.example.com") != null' >/dev/null 2>&1; then break; fi
      sleep 2
    done
    ready "${services[@]}"
    host docker inspect "${app}_auth_1" | jq -e '.[0].Config.Env | index("GOTRUE_SITE_URL=https://client.example.com") != null' >/dev/null
    verify_database
    echo "Verified the authentication redirect setting after the automatic restart"
    continue
  fi
  if [[ $stage == restart ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ready "${services[@]}"
    host docker inspect "${app}_auth_1" | jq -e '.[0].Config.Env | index("GOTRUE_SITE_URL=https://client.example.com") != null' >/dev/null
    verify_database
  fi
  host docker inspect "${app}_studio_1" | jq '.[0].Config.Env | map(select(startswith("SUPABASE_")))' > "$state/env"
  python3 "$tests/project.py" "$domain" "$state" "$mode" "$stage"
done
for service in "${services[@]}"; do
  name="${app}_${service}_1"
  [[ $(host docker inspect "$name" --format '{{.RestartCount}}') == 0 ]]
  if host docker logs "$name" 2>&1 | grep -Ei 'panic:|segmentation fault|fatal error|uncaught exception' > "$state/failures"; then
    echo "Unexpected startup failure in $service" >&2
    exit 1
  fi
done
echo "Verified Supabase $mode install, settings, APIs, Studio and persistence on $arch"
