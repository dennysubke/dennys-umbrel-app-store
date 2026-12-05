#!/usr/bin/env bash
set -euo pipefail
umask 077

scenario=${1:?expected fresh or upgrade}
app=denny-crafty
fixture="$RUNNER_TEMP/crafty-store"
repo="$fixture/repositories/umbrel-apps.git"
origin=http://127.0.0.1:18443
host() { docker exec crafty-host "$@"; }
umbrel() { host umbreld client "$@"; }
commit_package() {
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
wait_for_login() {
  for attempt in {1..90}; do
    if curl --noproxy '*' -fsS --max-time 5 "$origin/public/login" -o "$fixture/login.html" 2>/dev/null &&
      grep -q 'id="login-form"' "$fixture/login.html"; then return 0; fi
    sleep 2
  done
  echo 'Crafty did not serve its login form' >&2
  curl --noproxy '*' -sS -o /dev/null --max-time 5 \
    -w 'Gateway HTTP %{http_code}, redirect %{redirect_url}\n' "$origin/public/login" || true
  return 1
}
login() {
  jq -nc --arg password "$1" '{username:"admin",$password}' |
    curl --noproxy '*' -sS --max-time 15 --json @- "$origin/api/v2/auth/login/"
}

for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Crafty --password disposable-crafty-host >/dev/null
mkdir -p "$repo"
git -C "$repo" init -q --initial-branch=main
cp umbrel-app-store.yml "$repo/"
if [[ $scenario == upgrade ]]; then
  # Install the published 4.11.0 package first so Crafty generates its own password.
  git fetch -q --depth=1 origin 53a1a0c74661431aa8141a78951eace223d18eef
  git archive FETCH_HEAD "$app" | tar -x -C "$repo"
else
  cp -r "$app" "$repo/"
fi
commit_package 'Install Crafty'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
echo "Installing the $scenario test package"
umbrel apps.install.mutate --appId "$app"
wait_for_login

if [[ $scenario == upgrade ]]; then
  password=$(host docker exec crafty_container cat /crafty/app/config/default-creds.txt | jq -er .password)
  login "$password" | jq -e '.status == "ok" and (.data.token | length > 0)' >/dev/null
  cp -r "$app/." "$repo/$app/"
  commit_package 'Update Crafty'
  echo 'Waiting for Umbrel to offer the updated package'
  version=$(sed -n 's/^version: "\(.*\)"/\1/p' "$app/umbrel-app.yml")
  for attempt in {1..90}; do
    if umbrel apps.updates.query | jq -e --arg app "$app" --arg v "$version" \
      'any(.[]; .id == $app and .version == $v)' >/dev/null; then break; fi
    sleep 3
  done
  umbrel apps.update.mutate --appId "$app"
  umbrel apps.details.query --appId "$app" | jq -e --arg v "$version" '.version == $v' >/dev/null
else
  password=$(umbrel apps.details.query --appId "$app" | jq -er \
    '.credentials | select(.username == "admin") | .password | select(length == 64)')
  # Replace the first-login password using the normal profile API.
  token=$(login "$password" | jq -er 'select(.status == "ok") | .data.token | select(length > 0)')
  password=$(openssl rand -hex 24)
  jq -nc --arg password "$password" '{$password}' |
    curl --noproxy '*' -fsS --max-time 15 -X PATCH -H "Authorization: Bearer $token" \
      --json @- "$origin/api/v2/users/@me/" | jq -e '.status == "ok"' >/dev/null
  echo 'Restarting Crafty after changing the admin password'
  umbrel apps.stop.mutate --appId "$app" >/dev/null
  umbrel apps.start.mutate --appId "$app" >/dev/null
fi

wait_for_login
login "$password" | jq -e '.status == "ok" and (.data.token | length > 0)' >/dev/null
